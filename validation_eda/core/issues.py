"""Issue model and the stable issue-code catalogue.

Every issue is traceable to a column (field) and, where applicable, a source row.
Messages never contain cell values for names or identifiers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

SEVERITIES = ("error", "warning", "info")

# code -> (default severity, short description used in docs/issue_codes.md)
ISSUE_CODES: Dict[str, tuple] = {
    "NULL_REQUIRED": ("warning", "A required value is missing. It is never treated as zero."),
    "TYPE_MISMATCH": ("warning", "The value does not match the field's expected type."),
    "RANGE_VIOLATION": ("warning", "The value is outside the allowed range or not a whole number."),
    "CATEGORY_NOT_ALLOWED": ("warning", "The value is not in the field's allowed list."),
    "DATE_INVALID": ("warning", "The value is not a valid date in the configured locale format."),
    "DATE_OUT_OF_RANGE": ("warning", "The date is before the minimum date or in the future."),
    "DATE_AMBIGUOUS": ("warning", "The date can be read two ways (only when the ambiguity flag is enabled)."),
    "UNIT_NOT_DECLARED": ("warning", "A field that needs a unit has no unit in its header or run options."),
    "CURRENCY_NOT_DECLARED": ("warning", "No currency found in the header, values or run options."),
    "CURRENCY_MIXED": ("warning", "More than one currency was found. Values must not be combined."),
    "DUPLICATE_ROW": ("warning", "The whole record repeats an earlier record with the same key."),
    "DUPLICATE_KEY_CONFLICT": ("warning", "Records share a key but their other values differ; review needed."),
    "INCONSISTENT_ATTRIBUTE": ("warning", "The same identifier has different values for an attribute."),
    "OUTLIER": ("info", "The value is unusually high or low against the whole dataset. Flag only."),
    "ZERO_VALUE": ("info", "The value is a genuine zero. It is kept and not treated as missing."),
    "COLUMN_MISSING": ("error", "A required field has no mapped column in the data."),
    "MAPPING_NOT_CONFIRMED": ("warning", "A column's mapping needs confirmation, so dependent checks are blocked."),
    "NO_TIME_DIMENSION": ("info", "No valid date field, so trends over time are unavailable."),
    "INSUFFICIENT_PERIODS": ("info", "Fewer reporting periods than the minimum needed for trends."),
    "PERIOD_GAP": ("warning", "An entity is missing one or more periods between its first and last period."),
    "LOOKS_LIKE_DATE_UNMAPPED": ("info", "An unmapped column looks like a date. Suggestion only; mapping is unchanged."),
}


@dataclass
class Issue:
    issue_code: str
    severity: str
    field: Optional[str]
    source_row_number: Optional[int]
    message: str
    affected_kpis: List[str] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "issue_code": self.issue_code,
            "severity": self.severity,
            "field": self.field,
            "source_row_number": self.source_row_number,
            "message": self.message,
            "affected_kpis": list(self.affected_kpis),
            "details": dict(self.details),
        }


def make_issue(code: str, message: str, field: Optional[str] = None, row: Optional[int] = None,
               severity: Optional[str] = None, details: Optional[Dict[str, Any]] = None) -> Issue:
    if code not in ISSUE_CODES:
        raise KeyError(f"Unknown issue code: {code}")
    sev = severity or ISSUE_CODES[code][0]
    if sev not in SEVERITIES:
        raise ValueError(f"Bad severity: {sev}")
    return Issue(code, sev, field, row, message, [], details or {})
