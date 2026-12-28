"""Duplicate detection. Runs only where the sub-sector config defines a key. Flag only; nothing is deleted.

* Key parts must ALL match. A name alone is never a duplicate.
* Whole record identical -> DUPLICATE_ROW (the first row is used for calculations).
* Same key but other values differ -> DUPLICATE_KEY_CONFLICT (no row of the group is used until reviewed).
* Optional (customer/patient lists): same identifier but a different name -> DUPLICATE_KEY_CONFLICT.
* Messages carry row numbers and field names only, never names or IDs.
"""
from __future__ import annotations

from collections import defaultdict
from typing import List, Optional, Tuple

from ..parsing import norm_text
from .base import CheckContext


def _key_value(ctx: CheckContext, part: str, i: int, raw_cols) -> Optional[str]:
    if part == "period":
        return ctx.period[i]
    spec = ctx.cfg.fields[part]
    if spec.type == "date":
        v = ctx.values[part][i] if part in ctx.values and ctx.state[part][i] == "ok" else None
        return v.isoformat() if v else None
    raw = raw_cols[part][i]
    if not raw:
        return None
    return norm_text(raw, casefold=spec.role in ("name", "text"))


def run(ctx: CheckContext) -> None:
    d = ctx.cfg.duplicate
    info = {"configured": bool(d.key), "applied": False, "skipped_reason": None, "key": list(d.key),
            "duplicate_row_extras": 0, "key_conflict_groups": 0, "key_conflict_rows": 0,
            "identifier_conflict_rows": 0, "rows_without_complete_key": 0, "surplus_rows": 0}
    ctx.dup_info = info
    if not d.key:
        info["skipped_reason"] = "no_duplicate_key_configured"
        return
    pf = ctx.cfg.primary_date_field
    missing = []
    for k in d.key:
        if k == "period":
            if not pf or pf not in ctx.src:
                missing.append(pf or "primary_date_field")
        elif k not in ctx.src:
            missing.append(k)
    if missing:
        info["skipped_reason"] = "key_fields_not_mapped"
        info["missing_key_fields"] = missing
        ctx.hints.append({"type": "duplicate_key_missing", "fields": missing})
        return
    info["applied"] = True

    raw_cols = {p: ctx.col(p) for p in d.key if p != "period"}
    keys: List[Optional[Tuple]] = []
    for i in range(ctx.n):
        parts = tuple(_key_value(ctx, p, i, raw_cols) for p in d.key)
        keys.append(parts if all(parts) else None)
    info["rows_without_complete_key"] = sum(1 for k in keys if k is None)

    records = [tuple(norm_text(v) for v in row) for row in ctx.raw.itertuples(index=False, name=None)]
    groups = defaultdict(list)
    for i, k in enumerate(keys):
        if k is not None:
            groups[k].append(i)

    key_labels = ", ".join(ctx.cfg.fields[p].label if p != "period" else "reporting period" for p in d.key)
    for idxs in groups.values():
        if len(idxs) < 2:
            continue
        first = idxs[0]
        if all(records[i] == records[first] for i in idxs):
            for i in idxs[1:]:
                ctx.dup_status[i] = "duplicate_row"
                ctx.use[i] = False
                ctx.add("DUPLICATE_ROW", f"Row {ctx.row_no(i)} repeats row {ctx.row_no(first)} "
                        f"(same {key_labels}, identical record).", d.key[0] if d.key[0] != "period" else None, i,
                        details={"duplicate_of_row": ctx.row_no(first)})
            info["duplicate_row_extras"] += len(idxs) - 1
        else:
            for i in idxs:
                ctx.dup_status[i] = "key_conflict"
                ctx.use[i] = False
                others = [ctx.row_no(j) for j in idxs if j != i]
                ctx.add("DUPLICATE_KEY_CONFLICT", f"Row {ctx.row_no(i)} shares the same {key_labels} with row(s) "
                        f"{', '.join(map(str, others))} but other values differ; review needed.",
                        d.key[0] if d.key[0] != "period" else None, i, details={"conflicts_with_rows": others})
            info["key_conflict_groups"] += 1
            info["key_conflict_rows"] += len(idxs)
        info["surplus_rows"] += len(idxs) - 1

    if d.flag_identifier_conflict and d.identifier_field in raw_cols:
        ident = d.identifier_field
        others = [p for p in d.key if p not in (ident, "period")]
        by_id = defaultdict(list)
        for i in range(ctx.n):
            v = raw_cols[ident][i]
            if v:
                by_id[v].append(i)
        for idxs in by_id.values():
            base = None
            first = None
            for i in idxs:
                other_vals = tuple(_key_value(ctx, p, i, raw_cols) for p in others)
                if not all(other_vals):
                    continue
                if base is None:
                    base, first = other_vals, i
                elif other_vals != base:
                    ctx.add("DUPLICATE_KEY_CONFLICT",
                            f"Row {ctx.row_no(i)} has the same {ctx.cfg.fields[ident].label} as row {ctx.row_no(first)} "
                            f"but a different {', '.join(ctx.cfg.fields[p].label for p in others)}.", ident, i,
                            details={"same_identifier_as_row": ctx.row_no(first)})
                    info["identifier_conflict_rows"] += 1
    ctx.surplus_rows = info["surplus_rows"]
