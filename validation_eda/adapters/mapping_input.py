"""Input contract from the upload/mapping module.

ASSUMED SHAPE (the real format has not been confirmed with the mapping owner; adjust only this file):

    {"columns": [{"source": "Revenue (INR Lakh)", "field": "revenue_amount",
                  "status": "auto_mapped", "confidence": 0.97, "inferred_type": "money"}, ...]}

Statuses used: auto_mapped | confirmed | validation_warning | needs_confirmation | unmapped | rejected
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

USABLE = {"auto_mapped", "confirmed", "validation_warning"}
BLOCKING = {"needs_confirmation"}


@dataclass
class MappedColumn:
    source: str
    field: Optional[str] = None
    status: str = "auto_mapped"
    confidence: Optional[float] = None
    inferred_type: Optional[str] = None


@dataclass
class MappingInput:
    columns: List[MappedColumn] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MappingInput":
        cols = []
        for c in data.get("columns", []):
            cols.append(MappedColumn(source=c["source"], field=c.get("field"), status=c.get("status", "auto_mapped"),
                                     confidence=c.get("confidence"), inferred_type=c.get("inferred_type")))
        return cls(cols)

    def field_to_source(self) -> Dict[str, str]:
        out: Dict[str, str] = {}
        for c in self.columns:
            if c.field and c.status in USABLE and c.field not in out:
                out[c.field] = c.source
        return out

    def blocked(self) -> List[MappedColumn]:
        return [c for c in self.columns if c.field and c.status in BLOCKING]

    def unmapped(self) -> List[MappedColumn]:
        return [c for c in self.columns if (not c.field) or c.status in ("unmapped", "rejected")]

    def status_of(self, field_name: str) -> Optional[str]:
        for c in self.columns:
            if c.field == field_name:
                return c.status
        return None
