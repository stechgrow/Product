from __future__ import annotations

from typing import Any, Tuple

from ...config.schema import NUMERIC_TYPES, FieldSpec
from ..parsing import parse_boolean, parse_number
from . import date_check, range_check
from .base import CheckContext


def check_cell(ctx: CheckContext, spec: FieldSpec, i: int, raw: str) -> Tuple[str, Any]:
    """Validate one non-missing cell. Returns (state, parsed_value). Invalid values are never coerced."""
    t = spec.type
    if t in NUMERIC_TYPES:
        pn = parse_number(raw)
        if not pn.ok:
            ctx.add("TYPE_MISMATCH", f"Text found where a number is expected in '{spec.label}'.", spec.name, i,
                    details=ctx.safe_details(spec, value=raw[:30]))
            return "invalid", None
        if pn.currency:
            ctx.cell_currencies.setdefault(spec.name, set()).add(pn.currency)
        if pn.scale:
            ctx.cell_scales.setdefault(spec.name, set()).add(pn.scale)
        if not range_check.check_range(ctx, spec, i, pn.value):
            return "invalid", None
        if spec.flag_zero and pn.value == 0:
            ctx.add("ZERO_VALUE", f"'{spec.label}' is a genuine zero; kept as zero, not treated as missing.",
                    spec.name, i)
        return "ok", pn.value
    if t == "boolean":
        b = parse_boolean(raw)
        if b is None:
            ctx.add("TYPE_MISMATCH", f"'{spec.label}' must be yes/no or true/false.", spec.name, i)
            return "invalid", None
        return "ok", b
    if t == "date":
        ok, value = date_check.check_date(ctx, spec, i, raw)
        return ("ok", value) if ok else ("invalid", None)
    if t == "category" and spec.allowed:
        allowed = {a.casefold(): a for a in spec.allowed}
        hit = allowed.get(raw.casefold())
        if hit is None:
            ctx.add("CATEGORY_NOT_ALLOWED", f"'{spec.label}' has a value that is not in the allowed list.",
                    spec.name, i, details=ctx.safe_details(spec, value=raw[:40], allowed=list(spec.allowed)))
            return "invalid", None
        return "ok", hit
    return "ok", raw
