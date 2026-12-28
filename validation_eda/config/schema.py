"""Typed configuration for sectors and sub-sectors. Everything industry specific lives here, not in code."""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

TYPES = {"identifier", "text", "category", "boolean", "date", "money", "number", "integer", "percentage", "count"}
NUMERIC_TYPES = {"money", "number", "integer", "percentage", "count"}
ROLES = {"identifier", "name", "date", "measure", "category", "flag", "text"}
DEFAULT_ROLE = {"identifier": "identifier", "text": "text", "category": "category", "boolean": "flag",
                "date": "date", "money": "measure", "number": "measure", "integer": "measure",
                "percentage": "measure", "count": "measure"}


class ConfigError(ValueError):
    pass


@dataclass
class FieldSpec:
    name: str
    type: str
    label: str = ""
    role: str = ""
    required: bool = False
    min: Optional[float] = None
    max: Optional[float] = None
    allowed: List[str] = field(default_factory=list)
    sensitive: bool = False
    aliases: List[str] = field(default_factory=list)
    unit: Optional[str] = None
    unit_required: bool = False
    flag_zero: bool = False
    agg: str = "sum"
    summable: Optional[bool] = None
    trend: bool = False
    outlier: bool = False
    library: bool = True

    @property
    def is_numeric(self) -> bool:
        return self.type in NUMERIC_TYPES

    @property
    def has_rules(self) -> bool:
        """Only fields with at least one rule count towards the validity score."""
        return self.type in NUMERIC_TYPES or self.type in ("date", "boolean") or (self.type == "category" and bool(self.allowed))

    @property
    def can_sum(self) -> bool:
        return self.summable if self.summable is not None else self.type in ("money", "count")


@dataclass
class DuplicateConfig:
    key: List[str] = field(default_factory=list)          # field names, or 'period'
    identifier_field: Optional[str] = None
    flag_identifier_conflict: bool = False


@dataclass
class OutlierConfig:
    enabled: bool = True
    method: str = "iqr"
    k: float = 1.5
    min_values: int = 8


@dataclass
class QualityConfig:
    weights: Dict[str, float] = field(default_factory=lambda: {"completeness": 0.40, "validity": 0.35, "uniqueness": 0.25})
    bands: Dict[str, float] = field(default_factory=lambda: {"good": 90.0, "needs_review": 70.0})


@dataclass
class ReadinessConfig:
    blocked_ratio: float = 0.5


@dataclass
class AnalyticsConfig:
    top_n: int = 5
    correlation_min_n: int = 30
    default_bins: int = 10
    max_bins: int = 100


@dataclass
class SubSectorConfig:
    key: str
    name: str                       # name as it appears in the library's Industry Catalogue
    sector: str
    library_industry: str = ""
    locale: str = "IN"
    dayfirst: bool = True
    flag_ambiguous_dates: bool = False
    min_date: _dt.date = _dt.date(2000, 1, 1)
    allow_future_dates: bool = False
    min_periods: int = 3
    period_frequency: str = "month"
    primary_date_field: Optional[str] = None
    entity_field: Optional[str] = None
    null_tokens: List[str] = field(default_factory=lambda: [""])
    fields: Dict[str, FieldSpec] = field(default_factory=dict)
    duplicate: DuplicateConfig = field(default_factory=DuplicateConfig)
    outliers: OutlierConfig = field(default_factory=OutlierConfig)
    quality: QualityConfig = field(default_factory=QualityConfig)
    readiness: ReadinessConfig = field(default_factory=ReadinessConfig)
    analytics: AnalyticsConfig = field(default_factory=AnalyticsConfig)
    consistency: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[Dict[str, Any]] = field(default_factory=list)

    def required_fields(self) -> List[FieldSpec]:
        return [f for f in self.fields.values() if f.required]

    def numeric_fields(self) -> List[FieldSpec]:
        return [f for f in self.fields.values() if f.is_numeric]

    def sensitive_fields(self) -> set:
        return {f.name for f in self.fields.values() if f.sensitive}
