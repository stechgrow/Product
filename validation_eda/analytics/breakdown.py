from __future__ import annotations

from typing import Any, Dict, Optional

import pandas as pd

from ..core.engine import ValidationResult
from ..core.envelope import component
from .common import UnknownColumn, mapped_specs, pick_spec, unit_label, usable


def pick_dimension(result: ValidationResult, name: Optional[str] = None):
    cats = [s for s in mapped_specs(result, numeric=False) if s.type == "category"]
    if name:
        for s in cats:
            if s.name == name:
                return s
        raise UnknownColumn(name)
    df = usable(result)
    for s in cats:
        if 2 <= df[s.name].dropna().nunique() <= 50:
            return s
    return None


def build_breakdown(result: ValidationResult, field: Optional[str] = None, dimension: Optional[str] = None,
                    top_n: Optional[int] = None) -> Dict[str, Any]:
    spec = pick_spec(result, field)
    if spec is None:
        return component("unavailable", "NO_NUMERIC_FIELDS", "No numeric field is mapped, so no breakdown can be shown.")
    dim = pick_dimension(result, dimension)
    if dim is None:
        return component("unavailable", "NO_CATEGORY_FIELD", "No category column with at least two values is mapped, "
                         "so a breakdown cannot be shown.", recommendation="Add a category column such as a plan or product.")
    n = top_n or result.cfg.analytics.top_n
    df = usable(result)[[dim.name, spec.name]].dropna()
    if df.empty:
        return component("unavailable", "ALL_VALUES_MISSING", f"No valid values for {spec.label}.")
    agg = "sum" if spec.agg == "sum" else "mean"
    by = df.groupby(dim.name)[spec.name].agg(agg).sort_values(ascending=False)
    top = by.head(n)
    items = [{"label": str(k), "value": float(v)} for k, v in top.items()]
    rest = df[~df[dim.name].isin(top.index)]
    if len(rest):
        items.append({"label": "Other", "value": float(rest[spec.name].agg(agg))})
    return component("available", field=spec.name, dimension=dim.name, label=f"{spec.label} by {dim.label}",
                     unit=unit_label(result, spec), aggregation=agg, top_n=n, items=items)
