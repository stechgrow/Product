"""Validation engine: a pure function. mapping + raw rows + sub-sector config in, issues + normalized rows + scores out.

The API layer and any background worker both call run_validation(); there is no industry logic in this file.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pandas as pd

from ..adapters.mapping_input import MappingInput
from ..adapters.repositories import LibraryRepository
from ..config.schema import SubSectorConfig
from . import normalizer, quality_score, readiness, recommendations
from .checks import (consistency_check, currency_unit_check, duplicate_check, null_check, outlier_check,
                     period_check, type_check)
from .checks.base import CheckContext, EmptyDatasetError, RunOptions
from .issues import Issue
from .parsing import parse_date

__all__ = ["run_validation", "ValidationResult", "RunOptions", "EmptyDatasetError"]


@dataclass
class ValidationResult:
    sub_sector: str
    row_count: int
    issues: List[Issue]
    normalized: pd.DataFrame
    quality: Dict[str, Any]
    field_health: Dict[str, Dict[str, Any]]
    readiness: Optional[List[Dict[str, Any]]]
    recommendations: List[Dict[str, Any]]
    duplicates: Dict[str, Any]
    outliers: Dict[str, Any]
    periods: Dict[str, Any]
    currency: Dict[str, Dict[str, Any]]
    mapped_fields: Dict[str, str]
    unmapped_columns: List[str]
    cfg: SubSectorConfig = field(repr=False, default=None)
    options: RunOptions = field(repr=False, default=None)

    def issue_counts(self) -> Dict[str, Any]:
        by_sev, by_code = defaultdict(int), defaultdict(int)
        for i in self.issues:
            by_sev[i.severity] += 1
            by_code[i.issue_code] += 1
        return {"total": len(self.issues), "by_severity": dict(by_sev), "by_code": dict(sorted(by_code.items()))}


def _check_fields(ctx: CheckContext) -> None:
    cfg = ctx.cfg
    for spec in cfg.required_fields():
        ctx.required_cells += ctx.n
        if spec.name not in ctx.src:
            ctx.required_missing += ctx.n
            if ctx.mapping.status_of(spec.name) == "needs_confirmation":
                ctx.add("MAPPING_NOT_CONFIRMED", f"The mapping for '{spec.label}' needs confirmation; dependent "
                        "checks are blocked.", spec.name)
            else:
                ctx.add("COLUMN_MISSING", f"No column is mapped to the required field '{spec.label}'.", spec.name)
    for c in ctx.mapping.blocked():
        spec = cfg.fields.get(c.field)
        if spec and not spec.required:
            ctx.add("MAPPING_NOT_CONFIRMED", f"The mapping for '{spec.label}' needs confirmation; dependent "
                    "checks are blocked.", spec.name)

    for name, spec in cfg.fields.items():
        if name not in ctx.src:
            continue
        raws = ctx.col(name)
        vals: List[Any] = [None] * ctx.n
        states: List[str] = ["ok"] * ctx.n
        cnt = {"missing": 0, "invalid": 0, "checked": 0}
        for i, raw in enumerate(raws):
            if null_check.is_missing(raw, cfg.null_tokens):
                states[i] = "missing"
                cnt["missing"] += 1
                if spec.required:
                    ctx.required_missing += 1
                    null_check.report_missing(ctx, spec, i)
                continue
            state, value = type_check.check_cell(ctx, spec, i, raw)
            states[i], vals[i] = state, value
            if spec.has_rules:
                cnt["checked"] += 1
                if state == "invalid":
                    cnt["invalid"] += 1
        ctx.values[name], ctx.state[name], ctx.counters[name] = vals, states, cnt

    pf = cfg.primary_date_field
    if pf and pf in ctx.values:
        for i, v in enumerate(ctx.values[pf]):
            if v is not None:
                ctx.period[i] = f"{v.year:04d}-{v.month:02d}"


def _suggest_unmapped_dates(ctx: CheckContext) -> List[str]:
    names = []
    for c in ctx.mapping.unmapped():
        if c.source not in ctx.raw.columns:
            continue
        names.append(c.source)
        vals = [v for v in ctx.raw[c.source].tolist() if v]
        if len(vals) >= 5:
            ok = sum(1 for v in vals if parse_date(v, ctx.cfg.dayfirst, False).ok)
            if ok / len(vals) >= 0.8:
                ctx.add("LOOKS_LIKE_DATE_UNMAPPED", f"Column '{c.source}' is not mapped but most of its values look like "
                        "dates. This is only a suggestion; the mapping was not changed.", c.source)
    return names


def run_validation(df: pd.DataFrame, mapping: MappingInput, cfg: SubSectorConfig,
                   options: Optional[RunOptions] = None, library: Optional[LibraryRepository] = None) -> ValidationResult:
    options = options or RunOptions()
    if df is None or len(df) == 0:
        raise EmptyDatasetError("The dataset has no data rows.")
    ctx = CheckContext(df, cfg, mapping, options)

    _check_fields(ctx)
    currency_unit_check.run(ctx)
    consistency_check.run(ctx)
    duplicate_check.run(ctx)
    period_check.run(ctx)
    outlier_check.run(ctx)
    unmapped = _suggest_unmapped_dates(ctx)

    normalized = normalizer.build(ctx)
    quality = quality_score.compute(ctx)
    health = readiness.field_health(ctx)

    kpis: List[Dict[str, Any]] = []
    known: set = set()
    if library is not None and library.sub_sector_exists(cfg.name):
        kpis = library.get_kpis(cfg.name)
        known = library.known_fields(cfg.name)
    ready = readiness.compute(ctx, health, kpis, known) if library is not None else None

    field_to_kpis: Dict[str, List[str]] = defaultdict(list)
    for k in kpis:
        for f in k["required_fields"]:
            field_to_kpis[f].append(k["kpi"])
    for issue in ctx.issues:
        if issue.field in field_to_kpis:
            issue.affected_kpis = sorted(set(field_to_kpis[issue.field]))

    recs = recommendations.build(ctx, field_to_kpis)
    ctx.issues.sort(key=lambda x: ({"error": 0, "warning": 1, "info": 2}[x.severity], x.issue_code,
                                   x.source_row_number or 0))
    return ValidationResult(
        sub_sector=cfg.key, row_count=ctx.n, issues=ctx.issues, normalized=normalized, quality=quality,
        field_health=health, readiness=ready, recommendations=recs, duplicates=ctx.dup_info,
        outliers=ctx.outlier_info, periods=ctx.period_info, currency=ctx.currency_info,
        mapped_fields=dict(ctx.src), unmapped_columns=unmapped, cfg=cfg, options=options)
