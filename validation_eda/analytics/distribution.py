from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np

from ..core.engine import ValidationResult
from ..core.envelope import component
from .common import UnknownColumn, mapped_specs, unit_label, usable


def build_distribution(result: ValidationResult, column: Optional[str], bins: Optional[int] = None) -> Dict[str, Any]:
    spec = next((s for s in mapped_specs(result) if s.name == column), None)
    if spec is None:
        raise UnknownColumn(str(column))
    cfg = result.cfg.analytics
    nb = cfg.default_bins if bins is None else bins
    if not 1 <= nb <= cfg.max_bins:
        raise ValueError(f"bins must be between 1 and {cfg.max_bins}")
    s = usable(result)[spec.name].dropna()
    if s.empty:
        return component("unavailable", "ALL_VALUES_MISSING", f"No valid values for {spec.label}.")
    if spec.is_numeric:
        if s.nunique() == 1:
            v = float(s.iloc[0])
            return component("available", field=spec.name, label=f"Distribution of {spec.label}",
                             unit=unit_label(result, spec), bins=[{"from": v, "to": v, "count": int(len(s))}],
                             note="All values are identical.")
        counts, edges = np.histogram(s.to_numpy(dtype=float), bins=nb)
        bl = [{"from": float(edges[i]), "to": float(edges[i + 1]), "count": int(counts[i])} for i in range(len(counts))]
        return component("available", field=spec.name, label=f"Distribution of {spec.label}",
                         unit=unit_label(result, spec), bins=bl)
    vc = s.astype(str).value_counts()
    n = cfg.top_n
    items = [{"label": str(k), "count": int(v)} for k, v in vc.head(n).items()]
    if len(vc) > n:
        items.append({"label": "Other", "count": int(vc.iloc[n:].sum())})
    return component("available", field=spec.name, label=f"Distribution of {spec.label}", categories=items)
