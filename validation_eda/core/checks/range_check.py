from __future__ import annotations

from ...config.schema import FieldSpec
from .base import CheckContext


def check_range(ctx: CheckContext, spec: FieldSpec, i: int, value: float) -> bool:
    ok = True
    if spec.type in ("integer", "count") and value != int(value):
        ctx.add("RANGE_VIOLATION", f"'{spec.label}' must be a whole number.", spec.name, i,
                details=ctx.safe_details(spec, value=value))
        return False
    lo, hi = spec.min, spec.max
    if spec.type == "percentage":
        lo = 0 if lo is None else lo
        hi = 100 if hi is None else hi
    if lo is not None and value < lo:
        ctx.add("RANGE_VIOLATION", f"'{spec.label}' is below the allowed minimum ({lo:g}).", spec.name, i,
                details=ctx.safe_details(spec, value=value, minimum=lo))
        ok = False
    if hi is not None and value > hi:
        ctx.add("RANGE_VIOLATION", f"'{spec.label}' is above the allowed maximum ({hi:g}).", spec.name, i,
                details=ctx.safe_details(spec, value=value, maximum=hi))
        ok = False
    return ok
