from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ..core.engine import ValidationResult
from ..core.envelope import component
from .common import unit_label, usable

_TYPE_MAP = {"money": "currency", "number": "number", "integer": "number", "count": "number", "percentage": "percentage",
             "date": "date", "category": "category", "identifier": "identifier", "text": "text", "boolean": "boolean"}


class BadTableRequest(ValueError):
    pass


def build_table(result: ValidationResult, page: int = 1, page_size: int = 20, sort_key: Optional[str] = None,
                direction: str = "desc") -> Dict[str, Any]:
    if page < 1 or not 1 <= page_size <= 200 or direction not in ("asc", "desc"):
        raise BadTableRequest("page must be >= 1, page_size 1-200, direction asc|desc")
    hide = result.cfg.sensitive_fields()
    cols = [s for s in result.cfg.fields.values() if s.name in result.normalized.columns and s.name not in hide]
    if not cols:
        return component("unavailable", "NO_DISPLAYABLE_COLUMNS", "No non-sensitive mapped columns to show.")
    keys = [c.name for c in cols]
    primary = result.cfg.primary_date_field
    sort_key = sort_key or (primary if primary in keys else keys[0])
    if sort_key not in keys:
        raise BadTableRequest(f"sort key '{sort_key}' is not a displayable column")
    df = usable(result)[["__source_row"] + keys].copy()
    df = df.sort_values(sort_key, ascending=(direction == "asc"), na_position="last", kind="mergesort")
    total = len(df)
    pages = max(1, -(-total // page_size))
    chunk = df.iloc[(page - 1) * page_size: page * page_size]
    rows = []
    for _, rec in chunk.iterrows():
        row = {"source_row": int(rec["__source_row"])}
        for k in keys:
            v = rec[k]
            if isinstance(v, pd.Timestamp):
                v = v.date().isoformat() if not pd.isna(v) else None
            elif v is pd.NaT or (isinstance(v, float) and np.isnan(v)):
                v = None
            row[k] = v
        rows.append(row)
    columns = [{"key": c.name, "label": c.label, "type": _TYPE_MAP[c.type], "unit": unit_label(result, c) if c.type == "money" else None,
                "sortable": True} for c in cols]
    return component("available", columns=columns, rows=rows,
                     pagination={"page": page, "page_size": page_size, "total_rows": total, "total_pages": pages},
                     sort={"key": sort_key, "direction": direction})
