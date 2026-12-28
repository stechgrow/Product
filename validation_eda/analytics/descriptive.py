from __future__ import annotations

from typing import Any, Dict, List

from ..core.engine import ValidationResult
from ..core.envelope import component
from .common import mapped_specs, r, unit_label, usable


def summary_cards(result: ValidationResult) -> List[Dict[str, Any]]:
    df = usable(result)
    cards = []
    for spec in mapped_specs(result, numeric=True):
        s = df[spec.name].dropna()
        total = len(df)
        if s.empty:
            cards.append(component("unavailable", "ALL_VALUES_MISSING", f"No valid values for {spec.label}.",
                                   field=spec.name, label=spec.label, unit=unit_label(result, spec)))
            continue
        cards.append(component(
            "available", field=spec.name, label=spec.label, unit=unit_label(result, spec),
            stats={"count": int(s.count()), "missing": int(total - s.count()),
                   "sum": r(s.sum(), 2) if spec.can_sum else None, "mean": r(s.mean()), "median": r(s.median()),
                   "min": r(s.min()), "max": r(s.max()), "std": r(s.std(ddof=1)) if len(s) > 1 else None}))
    return cards
