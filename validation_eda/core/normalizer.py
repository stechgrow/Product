"""Builds the normalized dataset. The raw upload is never changed; invalid values stay invalid (NaN/NaT)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .checks.base import CheckContext


def build(ctx: CheckContext) -> pd.DataFrame:
    cols = {"__source_row": [ctx.row_no(i) for i in range(ctx.n)],
            "__use_in_analysis": list(ctx.use),
            "__dup_status": list(ctx.dup_status),
            "__period": list(ctx.period)}
    for name, spec in ctx.cfg.fields.items():
        if name not in ctx.src:
            continue
        vals = ctx.values[name]
        if spec.is_numeric:
            cols[name] = pd.Series([np.nan if v is None else float(v) for v in vals], dtype="float64")
        elif spec.type == "date":
            cols[name] = pd.to_datetime(pd.Series([v.isoformat() if v else None for v in vals]), errors="coerce")
        else:
            cols[name] = pd.Series(vals, dtype=object)
    df = pd.DataFrame({k: (v if isinstance(v, pd.Series) else pd.Series(v)) for k, v in cols.items()})
    df["__use_in_analysis"] = df["__use_in_analysis"].astype(bool)
    return df
