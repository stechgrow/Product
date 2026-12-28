"""Currency and unit detection. Never assumes a currency; never combines different currencies."""
from __future__ import annotations

from .base import CheckContext
from ..parsing import header_hints


def run(ctx: CheckContext) -> None:
    declared = (ctx.options.declared_currency or "").upper() or None
    all_codes = set()
    for spec in ctx.cfg.fields.values():
        if spec.name not in ctx.src:
            continue
        hints = header_hints(ctx.src[spec.name])
        if spec.type == "money":
            found = {}
            if hints["currency"]:
                found[hints["currency"]] = "header"
            for c in ctx.cell_currencies.get(spec.name, ()):
                found.setdefault(c, "values")
            if declared:
                found.setdefault(declared, "declared")
            scales = set(ctx.cell_scales.get(spec.name, set()))
            if hints["scale"]:
                scales.add(hints["scale"])
            scale = sorted(scales)[0] if scales else None
            if len(found) > 1:
                ctx.add("CURRENCY_MIXED", f"More than one currency found in '{spec.label}' ({', '.join(sorted(found))}); "
                        "values will not be combined.", spec.name, details={"currencies": sorted(found)})
                ctx.currency_info[spec.name] = {"currency": None, "scale": scale, "source": "mixed"}
            elif not found:
                ctx.add("CURRENCY_NOT_DECLARED", f"No currency found for '{spec.label}'. Confirm the currency; none is assumed.",
                        spec.name)
                ctx.currency_info[spec.name] = {"currency": None, "scale": scale, "source": None}
                ctx.hints.append({"type": "currency_missing", "field": spec.name})
            else:
                code, source = next(iter(found.items()))
                all_codes.add(code)
                ctx.currency_info[spec.name] = {"currency": code, "scale": scale, "source": source}
        if spec.unit_required:
            unit = hints["unit"] or ctx.options.declared_units.get(spec.name)
            if not unit:
                ctx.add("UNIT_NOT_DECLARED", f"No unit found for '{spec.label}'. A unit is required for this field.", spec.name)
    if len(all_codes) > 1:
        ctx.add("CURRENCY_MIXED", "Different fields use different currencies; do not add or compare them without a "
                "valid conversion.", None, details={"currencies": sorted(all_codes)})
