"""Recommendations: what to add or fix to unlock an analysis. Basic version: engine templates + config entries.

Each entry is {code, message, field, source}. `source` lets later, customer-approved rules be added as new entries
(for example source='customer_approved') without changing this structure.
"""
from __future__ import annotations

from typing import Any, Dict, List

from .checks.base import CheckContext


def build(ctx: CheckContext, field_to_kpis: Dict[str, List[str]]) -> List[Dict[str, Any]]:
    recs: List[Dict[str, Any]] = []

    def add(code, message, field=None, source="engine"):
        if not any(r["code"] == code and r["field"] == field for r in recs):
            recs.append({"code": code, "message": message, "field": field, "source": source})

    for spec in ctx.cfg.required_fields():
        if spec.name not in ctx.src and ctx.mapping.status_of(spec.name) != "needs_confirmation":
            kp = field_to_kpis.get(spec.name)
            extra = f" This unlocks: {', '.join(kp)}." if kp else ""
            add("ADD_COLUMN", f"Add a column for '{spec.label}'.{extra}", spec.name)
    for h in ctx.hints:
        t = h["type"]
        if t == "no_date":
            add("ADD_DATE_COLUMN", "Add a date column to see trends over time.")
        elif t == "few_periods":
            add("ADD_MORE_PERIODS", f"Upload at least {h['required']} months of data to see trends "
                f"({h['found']} found).")
        elif t == "duplicate_key_missing":
            add("ADD_UNIQUE_ID", "Add a unique ID column so duplicates can be checked. A name alone is not enough.")
        elif t == "currency_missing":
            lbl = ctx.cfg.fields[h["field"]].label
            add("DECLARE_CURRENCY", f"Confirm the currency for '{lbl}'. No currency is assumed.", h["field"])
    if ctx.mapping.blocked():
        add("CONFIRM_MAPPING", "Confirm the column mapping so dependent checks can run.")
    has_category = any(s.type == "category" and s.name in ctx.src and len({v for v in ctx.col(s.name) if v}) > 1
                       for s in ctx.cfg.fields.values())
    if not has_category and any(s.type == "category" for s in ctx.cfg.fields.values()):
        add("ADD_CATEGORY_COLUMN", "Add a category column (for example a plan, product or region) to see a breakdown.")
    for r in ctx.cfg.recommendations:
        if r.get("when_field_missing") and r["when_field_missing"] not in ctx.src:
            add(r["code"], r["message"], r["when_field_missing"], source=r.get("source", "config"))
    return recs
