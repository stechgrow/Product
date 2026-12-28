"""KPI readiness: is the DATA behind each KPI healthy? This module never calculates or approves a KPI."""
from __future__ import annotations

from typing import Any, Dict, List, Set

from .checks.base import CheckContext


def field_health(ctx: CheckContext) -> Dict[str, Dict[str, Any]]:
    out = {}
    for name, spec in ctx.cfg.fields.items():
        mapped = name in ctx.src
        c = ctx.counters.get(name, {"missing": 0, "invalid": 0, "checked": 0})
        n = ctx.n
        out[name] = {
            "mapped": mapped,
            "source_column": ctx.src.get(name),
            "mapping_status": ctx.mapping.status_of(name),
            "rows": n,
            "missing": c["missing"] if mapped else n,
            "invalid": c["invalid"] if mapped else 0,
            "missing_ratio": round(c["missing"] / n, 4) if mapped and n else (1.0 if not mapped else 0.0),
            "invalid_ratio": round(c["invalid"] / n, 4) if mapped and n else 0.0,
        }
    return out


def compute(ctx: CheckContext, health: Dict[str, Dict[str, Any]], kpis: List[Dict[str, Any]],
            known: Set[str]) -> List[Dict[str, Any]]:
    limit = ctx.cfg.readiness.blocked_ratio
    results = []
    for k in kpis:
        fields = []
        for f in k["required_fields"]:
            h = health.get(f)
            if h and h["mapped"]:
                if h["missing_ratio"] >= limit or h["invalid_ratio"] >= limit:
                    st, why = "blocked", f"{int(max(h['missing_ratio'], h['invalid_ratio']) * 100)}% of values are missing or invalid."
                elif h["missing"] or h["invalid"]:
                    st, why = "warning", f"{h['missing']} missing and {h['invalid']} invalid value(s)."
                else:
                    st, why = "ok", None
            elif ctx.mapping.status_of(f) == "needs_confirmation":
                st, why = "blocked", "The column mapping needs confirmation."
            elif f not in known and f not in ctx.cfg.fields:
                st, why = "blocked", "Cannot resolve: this field is not defined in the library for this sub-sector."
            else:
                st, why = "blocked", "No column is mapped to this field."
            fields.append({"field": f, "status": st, "reason": why})
        statuses = {x["status"] for x in fields}
        overall = "blocked" if "blocked" in statuses else "warning" if "warning" in statuses else "ready"
        results.append({"kpi": k["kpi"], "status": overall, "required_fields": fields,
                        "note": "Readiness of the data only. Eligibility and calculation belong to the KPI engine."})
    return results
