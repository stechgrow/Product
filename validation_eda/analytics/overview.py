from __future__ import annotations

from typing import Any, Dict

from ..core.engine import ValidationResult
from .common import usable


def build_overview(result: ValidationResult) -> Dict[str, Any]:
    df = result.normalized
    used = usable(result)
    pf = result.cfg.primary_date_field
    date_range = None
    if pf in df.columns and df[pf].notna().any():
        date_range = {"start": df[pf].min().date().isoformat(), "end": df[pf].max().date().isoformat()}
    missing = {n: {"missing": h["missing"], "missing_ratio": h["missing_ratio"], "invalid": h["invalid"]}
               for n, h in result.field_health.items() if h["mapped"]}
    return {
        "row_count": result.row_count,
        "rows_used_in_analysis": int(len(used)),
        "rows_excluded_from_analysis": int(result.row_count - len(used)),
        "mapped_field_count": len(result.mapped_fields),
        "unmapped_columns": list(result.unmapped_columns),
        "required_fields_missing": [n for n, s in result.cfg.fields.items() if s.required and n not in result.mapped_fields],
        "date_range": date_range,
        "periods_available": result.periods.get("distinct_periods", 0),
        "missing_by_field": missing,
        "duplicates": {"configured": result.duplicates.get("configured"), "applied": result.duplicates.get("applied"),
                       "skipped_reason": result.duplicates.get("skipped_reason"),
                       "duplicate_rows": result.duplicates.get("duplicate_row_extras", 0),
                       "key_conflict_rows": result.duplicates.get("key_conflict_rows", 0),
                       "identifier_conflict_rows": result.duplicates.get("identifier_conflict_rows", 0)},
        "exclusion_policy": "Duplicates are flagged, never deleted. For calculations the first of identical duplicate "
                            "rows is used and key-conflict rows are held out until reviewed.",
    }
