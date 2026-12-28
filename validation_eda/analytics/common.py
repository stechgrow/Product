"""Helpers shared by the analytics builders. Statistics only; no AI, no industry logic."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ..config.schema import FieldSpec
from ..core.engine import ValidationResult


class UnknownColumn(ValueError):
    pass


def usable(result: ValidationResult) -> pd.DataFrame:
    df = result.normalized
    return df[df["__use_in_analysis"]]


def mapped_specs(result: ValidationResult, numeric: Optional[bool] = None) -> List[FieldSpec]:
    out = []
    for name, spec in result.cfg.fields.items():
        if name in result.normalized.columns:
            if numeric is None or spec.is_numeric == numeric:
                out.append(spec)
    return out


def unit_label(result: ValidationResult, spec: FieldSpec) -> Optional[str]:
    if spec.type == "money":
        ci = result.currency.get(spec.name) or {}
        parts = [p for p in (ci.get("currency"), ci.get("scale")) if p]
        return " ".join(parts) if parts else None
    if spec.type == "percentage":
        return "%"
    if spec.type == "count":
        return "count"
    return spec.unit


def r(x: Any, nd: int = 4) -> Optional[float]:
    if x is None:
        return None
    x = float(x)
    return None if (np.isnan(x) or np.isinf(x)) else round(x, nd)


def pick_spec(result: ValidationResult, name: Optional[str], prefer_trend: bool = True) -> Optional[FieldSpec]:
    specs = mapped_specs(result, numeric=True)
    if name:
        for s in specs:
            if s.name == name:
                return s
        raise UnknownColumn(name)
    if prefer_trend:
        for s in specs:
            if s.trend:
                return s
    return specs[0] if specs else None


def currency_meta(result: ValidationResult) -> Dict[str, Any]:
    codes = {v["currency"] for v in result.currency.values() if v.get("currency")}
    srcs = {v["source"] for v in result.currency.values() if v.get("source")}
    if any(v.get("source") == "mixed" for v in result.currency.values()) or len(codes) > 1:
        return {"currency": "mixed", "currency_source": "mixed"}
    if len(codes) == 1:
        return {"currency": next(iter(codes)), "currency_source": {"header": "detected_from_data",
                "values": "detected_from_data", "declared": "declared_by_user"}.get(sorted(srcs)[0], "detected_from_data")}
    return {"currency": None, "currency_source": None}
