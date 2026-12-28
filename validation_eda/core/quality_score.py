"""Data-quality score = weighted completeness, validity and uniqueness (weights come from config).

PROPOSED component definitions (to be confirmed):
  completeness = 1 - missing required cells / required cells
  validity     = 1 - invalid cells / checked cells   (only fields with at least one rule are checked)
  uniqueness   = 1 - surplus duplicate rows / total rows   (1.0 when no duplicate key applies)
Outliers, zero values and period gaps are flags; they do not change the score.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from .checks.base import CheckContext


def band(score: float, bands: Dict[str, float]) -> str:
    if score >= bands["good"]:
        return "good"
    if score >= bands["needs_review"]:
        return "needs_review"
    return "poor"


def compute(ctx: CheckContext) -> Dict[str, Any]:
    cfg = ctx.cfg
    checked = sum(c["checked"] for c in ctx.counters.values())
    invalid = sum(c["invalid"] for c in ctx.counters.values())
    comp: Dict[str, Optional[float]] = {
        "completeness": (1 - ctx.required_missing / ctx.required_cells) if ctx.required_cells else None,
        "validity": (1 - invalid / checked) if checked else None,
        "uniqueness": (1 - ctx.surplus_rows / ctx.n) if ctx.n else None,
    }
    detail = {
        "completeness": {"numerator": ctx.required_cells - ctx.required_missing, "denominator": ctx.required_cells,
                         "meaning": "required cells that have a value / required cells"},
        "validity": {"numerator": checked - invalid, "denominator": checked,
                     "meaning": "valid cells / cells checked against a rule"},
        "uniqueness": {"numerator": ctx.n - ctx.surplus_rows, "denominator": ctx.n,
                       "meaning": "rows that are not surplus duplicates / total rows",
                       "applied": bool(ctx.dup_info.get("applied"))},
    }
    weights = cfg.quality.weights
    avail = {k: w for k, w in weights.items() if comp[k] is not None}
    total_w = sum(avail.values())
    if not avail or total_w == 0:
        return {"overall_score": None, "band": None, "components": {}, "explanation": "No score could be calculated."}
    overall = 100 * sum(comp[k] * w / total_w for k, w in avail.items())
    components = {}
    for k in weights:
        components[k] = {
            "score": None if comp[k] is None else round(100 * comp[k], 1),
            "weight": weights[k],
            "effective_weight": round(avail[k] / total_w, 4) if k in avail else 0.0,
            **detail[k],
        }
    parts = " + ".join(f"{components[k]['effective_weight'] * 100:g}% x {k} ({components[k]['score']})" for k in avail)
    note = "" if len(avail) == len(weights) else " Some components could not be calculated, so the remaining weights were rescaled."
    return {
        "overall_score": round(overall, 1),
        "band": band(overall, cfg.quality.bands),
        "components": components,
        "explanation": f"Score = {parts} = {round(overall, 1)}.{note} Outliers, zero values and period gaps are shown as flags "
                       "and do not change the score.",
        "weights_source": "config",
    }
