"""Time dimension, minimum history and missing periods (monthly)."""
from __future__ import annotations

from collections import defaultdict

from .base import CheckContext


def _ordinal(p: str) -> int:
    y, m = p.split("-")
    return int(y) * 12 + int(m) - 1


def _label(o: int) -> str:
    return f"{o // 12:04d}-{o % 12 + 1:02d}"


def run(ctx: CheckContext) -> None:
    cfg = ctx.cfg
    pf = cfg.primary_date_field
    info = {"time_dimension": False, "periods": [], "distinct_periods": 0, "min_periods": cfg.min_periods,
            "gap_entities": 0}
    ctx.period_info.update(info)
    if not pf or pf not in ctx.src or not any(s == "ok" for s in ctx.state.get(pf, [])):
        ctx.add("NO_TIME_DIMENSION", "No valid date field is available, so trends over time cannot be shown.", pf)
        ctx.hints.append({"type": "no_date"})
        return
    used = sorted({ctx.period[i] for i in range(ctx.n) if ctx.period[i] and ctx.use[i]})
    ctx.period_info.update({"time_dimension": True, "periods": used, "distinct_periods": len(used)})
    if len(used) < cfg.min_periods:
        ctx.add("INSUFFICIENT_PERIODS", f"Only {len(used)} reporting month(s) found; at least {cfg.min_periods} are "
                "needed for trends.", pf, details={"found": len(used), "required": cfg.min_periods})
        ctx.hints.append({"type": "few_periods", "found": len(used), "required": cfg.min_periods})
    ef = cfg.entity_field
    if ef and ef in ctx.src:
        ids = ctx.col(ef)
        per = defaultdict(set)
        first_row = {}
        for i in range(ctx.n):
            if ids[i]:
                first_row.setdefault(ids[i], i)
                if ctx.period[i] and ctx.use[i]:
                    per[ids[i]].add(_ordinal(ctx.period[i]))
        for ent, ords in per.items():
            lo, hi = min(ords), max(ords)
            missing = [_label(o) for o in range(lo, hi + 1) if o not in ords]
            if missing:
                ctx.period_info["gap_entities"] += 1
                ctx.add("PERIOD_GAP", f"An entity is missing {len(missing)} period(s) between {_label(lo)} and "
                        f"{_label(hi)}.", pf, first_row[ent], details={"missing_periods": missing[:12]})
