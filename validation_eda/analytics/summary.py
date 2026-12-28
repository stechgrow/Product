"""Assembles the analysis-summary and automated-EDA payloads (shape matches analysis_summary_mock.json)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..core.engine import ValidationResult
from ..core.envelope import envelope
from . import breakdown, correlation, descriptive, distribution, overview, table, trend
from .common import currency_meta, mapped_specs


def _date_fmt(result: ValidationResult) -> str:
    return "DD/MM/YYYY" if result.cfg.dayfirst else "MM/DD/YYYY"


def _warnings(result: ValidationResult) -> List[Dict[str, Any]]:
    out = []
    for name, h in result.field_health.items():
        if not h["mapped"]:
            continue
        label = result.cfg.fields[name].label
        if h["missing"]:
            out.append({"code": "NULL_REQUIRED" if result.cfg.fields[name].required else "VALUES_MISSING",
                        "severity": "warning", "field": name,
                        "message": f"{h['missing']} value(s) are missing in {label}. They are not counted as zero."})
        if h["invalid"]:
            out.append({"code": "INVALID_VALUES", "severity": "warning", "field": name,
                        "message": f"{h['invalid']} invalid value(s) in {label} were left out of the calculations."})
    return out


def meta(result: ValidationResult, fields_used: Optional[List[str]] = None) -> Dict[str, Any]:
    m = {"sub_sector": result.cfg.name, "date_format": _date_fmt(result),
         "fields_used": fields_used or list(result.mapped_fields),
         "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    m.update(currency_meta(result))
    return m


def analysis_summary(result: ValidationResult, page: int = 1, page_size: int = 20, sort_key: Optional[str] = None,
                     direction: str = "desc") -> Dict[str, Any]:
    cards = descriptive.summary_cards(result)
    if not any(c["status"] == "available" for c in cards):
        return envelope("unavailable", None, "NO_NUMERIC_FIELDS",
                        "No numeric columns with valid values are mapped, so there is nothing to summarise.",
                        meta(result), [], result.recommendations)
    ov = overview.build_overview(result)
    tr, bd = trend.build_trend(result), breakdown.build_breakdown(result)
    data = {
        "dataset": {"row_count": ov["row_count"], "date_range": ov["date_range"], "periods_available": ov["periods_available"]},
        "summary_cards": cards,
        "charts": {"trend": tr, "breakdown": bd, "distribution": distribution.build_distribution(
            result, next(c["field"] for c in cards if c["status"] == "available"))},
        "table": table.build_table(result, page, page_size, sort_key, direction),
    }
    return envelope("available", data, None, None, meta(result), _warnings(result), result.recommendations)


def automated_eda(result: ValidationResult) -> Dict[str, Any]:
    cards = descriptive.summary_cards(result)
    data = {
        "overview": overview.build_overview(result),
        "summary_cards": cards,
        "distributions": {s.name: distribution.build_distribution(result, s.name) for s in mapped_specs(result)
                          if s.is_numeric or s.type == "category"},
        "correlations": correlation.build_correlations(result),
    }
    return envelope("available", data, None, None, meta(result), _warnings(result), result.recommendations)
