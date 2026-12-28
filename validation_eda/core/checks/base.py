"""Shared state for one validation run. Checks mutate the context; nothing touches the raw data."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional, Set

import pandas as pd

from ...adapters.mapping_input import MappingInput
from ...config.schema import FieldSpec, SubSectorConfig
from ..issues import Issue, make_issue


class EmptyDatasetError(Exception):
    """The dataset has no data rows."""


@dataclass
class RunOptions:
    as_of: date = field(default_factory=date.today)
    declared_currency: Optional[str] = None            # user-confirmed currency code, e.g. "INR"
    declared_units: Dict[str, str] = field(default_factory=dict)
    row_offset: int = 2                                 # source row 2 = first data row (row 1 = header)


class CheckContext:
    def __init__(self, df: pd.DataFrame, cfg: SubSectorConfig, mapping: MappingInput, options: RunOptions):
        raw = df.reset_index(drop=True).astype(object)
        raw = raw.where(raw.notna(), "")
        self.raw: pd.DataFrame = raw.map(lambda v: str(v).strip())
        self.n = len(self.raw)
        self.cfg, self.mapping, self.options = cfg, mapping, options
        self.src: Dict[str, str] = {f: s for f, s in mapping.field_to_source().items() if s in self.raw.columns}
        self.issues: List[Issue] = []
        self.values: Dict[str, List[Any]] = {}
        self.state: Dict[str, List[str]] = {}            # ok | missing | invalid
        self.counters: Dict[str, Dict[str, int]] = {}
        self.cell_currencies: Dict[str, Set[str]] = {}
        self.cell_scales: Dict[str, Set[str]] = {}
        self.currency_info: Dict[str, Dict[str, Any]] = {}
        self.required_cells = 0
        self.required_missing = 0
        self.period: List[Optional[str]] = [None] * self.n
        self.use: List[bool] = [True] * self.n
        self.dup_status: List[str] = ["unique"] * self.n
        self.surplus_rows = 0
        self.dup_info: Dict[str, Any] = {}
        self.outlier_info: Dict[str, Any] = {}
        self.period_info: Dict[str, Any] = {}
        self.hints: List[Dict[str, Any]] = []            # inputs for recommendations

    # ------------------------------------------------------------------ helpers
    def row_no(self, i: int) -> int:
        return i + self.options.row_offset

    def col(self, field_name: str) -> List[str]:
        return self.raw[self.src[field_name]].tolist()

    def add(self, code: str, message: str, field_name: Optional[str] = None, i: Optional[int] = None,
            severity: Optional[str] = None, details: Optional[Dict[str, Any]] = None) -> None:
        row = self.row_no(i) if i is not None else None
        self.issues.append(make_issue(code, message, field_name, row, severity, details))

    def safe_details(self, spec: FieldSpec, **kw: Any) -> Dict[str, Any]:
        """Details never carry values of sensitive fields or of name/identifier fields."""
        if spec.sensitive or spec.role in ("name", "identifier"):
            return {}
        return kw

    def sensitive(self) -> Set[str]:
        return self.cfg.sensitive_fields()
