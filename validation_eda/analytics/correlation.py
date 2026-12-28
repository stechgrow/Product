from __future__ import annotations

from typing import Any, Dict

import numpy as np

from ..core.engine import ValidationResult
from ..core.envelope import component
from .common import mapped_specs, r, usable


def build_correlations(result: ValidationResult) -> Dict[str, Any]:
    specs = mapped_specs(result, numeric=True)
    if len(specs) < 2:
        return component("unavailable", "INSUFFICIENT_FIELDS", "At least two numeric fields are needed for correlations.")
    min_n = result.cfg.analytics.correlation_min_n
    df = usable(result)
    names = [s.name for s in specs]
    m, counts, any_ok = [], [], False
    for a in names:
        row, crow = [], []
        for b in names:
            if a == b:
                col = df[a].dropna()
                crow.append(int(len(col)))
                row.append(1.0 if len(col) >= 1 and col.nunique() >= 2 else None)
                continue
            pair = df[[a, b]].dropna()
            crow.append(int(len(pair)))
            if len(pair) < min_n or pair[a].nunique() < 2 or pair[b].nunique() < 2:
                row.append(None)
            else:
                row.append(r(np.corrcoef(pair[a], pair[b])[0, 1]))
                any_ok = True
        m.append(row)
        counts.append(crow)
    if not any_ok:
        return component("insufficient_data", "INSUFFICIENT_ROWS",
                         f"Correlations need at least {min_n} rows with both values present.", min_rows_required=min_n)
    return component("available", fields=names, labels=[s.label for s in specs], matrix=m, pair_counts=counts,
                     min_rows_required=min_n, method="pearson")
