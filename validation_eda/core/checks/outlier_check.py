"""Outlier detection: flag only, whole-dataset IQR. Peer-group comparison is intentionally NOT built in Release 1."""
from __future__ import annotations

import numpy as np

from .base import CheckContext


def run(ctx: CheckContext) -> None:
    oc = ctx.cfg.outliers
    info = {"enabled": oc.enabled, "method": oc.method, "k": oc.k, "min_values": oc.min_values,
            "scope": "whole_dataset", "peer_groups": "not_implemented_in_release_1", "fields": {}, "flagged": 0}
    ctx.outlier_info = info
    if not oc.enabled:
        return
    for spec in ctx.cfg.fields.values():
        if not (spec.outlier and spec.is_numeric and spec.name in ctx.src):
            continue
        rows = [i for i in range(ctx.n) if ctx.state[spec.name][i] == "ok" and ctx.use[i]]
        vals = np.array([ctx.values[spec.name][i] for i in rows], dtype=float)
        entry = {"n": len(rows), "flagged_rows": [], "skipped_reason": None}
        info["fields"][spec.name] = entry
        if len(rows) < oc.min_values:
            entry["skipped_reason"] = "too_few_values"
            continue
        q1, q3 = np.percentile(vals, [25, 75])
        iqr = q3 - q1
        if iqr == 0:
            entry["skipped_reason"] = "no_spread"
            continue
        lo, hi = q1 - oc.k * iqr, q3 + oc.k * iqr
        entry.update({"q1": float(q1), "q3": float(q3), "lower_bound": float(lo), "upper_bound": float(hi)})
        for i, v in zip(rows, vals):
            if v < lo or v > hi:
                direction = "high" if v > hi else "low"
                entry["flagged_rows"].append(ctx.row_no(i))
                info["flagged"] += 1
                ctx.add("OUTLIER", f"'{spec.label}' is unusually {direction} compared with the whole dataset "
                        f"(flag only; the value is kept).", spec.name, i,
                        details=ctx.safe_details(spec, value=float(v), lower_bound=float(lo), upper_bound=float(hi),
                                                 direction=direction))
