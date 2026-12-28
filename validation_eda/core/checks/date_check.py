from __future__ import annotations

from datetime import date
from typing import Optional, Tuple

from ...config.schema import FieldSpec
from ..parsing import parse_date
from .base import CheckContext


def check_date(ctx: CheckContext, spec: FieldSpec, i: int, raw: str) -> Tuple[bool, Optional[date]]:
    cfg = ctx.cfg
    fmt = "day-first (DD/MM/YYYY)" if cfg.dayfirst else "month-first (MM/DD/YYYY)"
    p = parse_date(raw, cfg.dayfirst, cfg.flag_ambiguous_dates)
    if p.status == "ambiguous":
        ctx.add("DATE_AMBIGUOUS", f"'{spec.label}' can be read two ways; confirm the date format.", spec.name, i)
        return False, None
    if not p.ok:
        ctx.add("DATE_INVALID", f"'{spec.label}' is not a valid date in {fmt} format ({p.reason}).", spec.name, i)
        return False, None
    if p.value < cfg.min_date or (not cfg.allow_future_dates and p.value > ctx.options.as_of):
        ctx.add("DATE_OUT_OF_RANGE", f"'{spec.label}' is outside the allowed date range "
                f"({cfg.min_date.isoformat()} to {ctx.options.as_of.isoformat()}).", spec.name, i)
        return False, None
    return True, p.value
