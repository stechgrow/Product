"""Same identifier, different attribute values (e.g. one startup with two names). Flag only; messages carry no values."""
from __future__ import annotations

from collections import Counter, defaultdict

from ..parsing import norm_text
from .base import CheckContext


def run(ctx: CheckContext) -> None:
    flagged = 0
    for entry in ctx.cfg.consistency:
        ident = entry["identifier"]
        if ident not in ctx.src:
            continue
        ids = ctx.col(ident)
        groups = defaultdict(list)
        for i, v in enumerate(ids):
            if v:
                groups[v].append(i)
        for fname in entry["fields"]:
            if fname not in ctx.src:
                continue
            spec = ctx.cfg.fields[fname]
            vals = [norm_text(v, casefold=True) for v in ctx.col(fname)]
            for idxs in groups.values():
                seen = [vals[i] for i in idxs if vals[i]]
                if len(set(seen)) < 2:
                    continue
                baseline = Counter(seen).most_common(1)[0][0]
                for i in idxs:
                    if vals[i] and vals[i] != baseline:
                        ctx.add("INCONSISTENT_ATTRIBUTE",
                                f"'{spec.label}' differs from the other rows that share the same "
                                f"'{ctx.cfg.fields[ident].label}'.", fname, i)
                        flagged += 1
    ctx.period_info["inconsistent_cells"] = flagged
