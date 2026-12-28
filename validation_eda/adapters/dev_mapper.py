"""DEV/TEST STAND-IN ONLY. Column mapping is owned by the mapping module, not by this module.

It exists so sample data and tests can run without the real mapping service. It only does exact-name
and alias matching from the sub-sector config. It never guesses.
"""
from __future__ import annotations

import re
from typing import List

from ..config.schema import SubSectorConfig
from .mapping_input import MappedColumn, MappingInput


def normalise_header(header: str) -> str:
    h = re.sub(r"\([^)]*\)", " ", header or "")          # drop "(INR Lakh)" style hints
    h = re.sub(r"[^0-9a-zA-Z]+", "_", h.lower()).strip("_")
    return h


def map_headers(columns: List[str], cfg: SubSectorConfig) -> MappingInput:
    lookup = {}
    for spec in cfg.fields.values():
        lookup[normalise_header(spec.name)] = spec.name
        for a in spec.aliases:
            lookup.setdefault(normalise_header(a), spec.name)
    out, used = [], set()
    for col in columns:
        field = lookup.get(normalise_header(col))
        if field and field not in used:
            used.add(field)
            out.append(MappedColumn(col, field, "auto_mapped", 1.0))
        else:
            out.append(MappedColumn(col, None, "unmapped"))
    return MappingInput(out)
