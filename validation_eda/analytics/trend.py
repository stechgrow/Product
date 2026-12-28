"""A measure over time. Needs a valid date field and at least `min_periods` periods with data. Gaps stay null, never 0."""
from __future__ import annotations

from typing import Any, Dict, Optional

import pandas as pd

from ..core.engine import ValidationResult
from ..core.envelope import component
from .common import pick_spec, unit_label, usable


def build_trend(result: ValidationResult, field: Optional[str] = None) -> Dict[str, Any]:
    cfg = result.cfg
    spec = pick_spec(result, field)
    if spec is None:
        return component("unavailable", "NO_NUMERIC_FIELDS", "No numeric field is mapped, so no trend can be shown.")
    if not result.periods.get("time_dimension"):
        return component("unavailable", "NO_TIME_DIMENSION", "No valid date field is available, so no trend can be shown.",
                         recommendation="Add a date column to see trends over time.")
    df = usable(result)
    df = df[df["__period"].notna() & df[spec.name].notna()]
    g = df.groupby("__period")[spec.name]
    agg = g.sum() if spec.agg == "sum" else g.mean()
    counts = g.count()
    found = len(agg)
    if found < cfg.min_periods:
        return component("insufficient_data", "INSUFFICIENT_PERIODS",
                         f"Only {found} reporting month(s) have data. At least {cfg.min_periods} are needed to show a trend.",
                         field=spec.name, label=spec.label, min_periods_required=cfg.min_periods, periods_found=found,
                         points=None)
    full = pd.period_range(agg.index.min(), agg.index.max(), freq="M").astype(str)
    ent = cfg.entity_field if cfg.entity_field in df.columns else None
    first_seen = df.groupby(ent)["__period"].min() if ent else None
    points, partial = [], 0
    for p in full:
        pt = {"period": p, "value": float(agg[p]) if p in agg.index else None,
              "records": int(counts[p]) if p in counts.index else 0}
        if ent:
            expected = int((first_seen <= p).sum())
            reporting = int(df[df["__period"] == p][ent].nunique())
            pt.update({"entities_expected": expected, "entities_reporting": reporting,
                       "complete": reporting == expected and pt["value"] is not None})
            if not pt["complete"]:
                partial += 1
        points.append(pt)
    out = component("available", field=spec.name, label=spec.label, unit=unit_label(result, spec),
                    aggregation=spec.agg, min_periods_required=cfg.min_periods, points=points, partial_periods=partial)
    if partial:
        out["note"] = ("Some periods are missing data for one or more entities, so those totals are understated. "
                       "Missing values are not treated as zero.")
    return out
