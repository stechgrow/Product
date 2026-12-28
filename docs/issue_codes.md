# Issue codes

Stable codes returned in `issue_code`. Severity is the default; a config or check may raise or lower it.

| Code | Default severity | Meaning |
|---|---|---|
| `CATEGORY_NOT_ALLOWED` | warning | The value is not in the field's allowed list. |
| `COLUMN_MISSING` | error | A required field has no mapped column in the data. |
| `CURRENCY_MIXED` | warning | More than one currency was found. Values must not be combined. |
| `CURRENCY_NOT_DECLARED` | warning | No currency found in the header, values or run options. |
| `DATE_AMBIGUOUS` | warning | The date can be read two ways (only when the ambiguity flag is enabled). |
| `DATE_INVALID` | warning | The value is not a valid date in the configured locale format. |
| `DATE_OUT_OF_RANGE` | warning | The date is before the minimum date or in the future. |
| `DUPLICATE_KEY_CONFLICT` | warning | Records share a key but their other values differ; review needed. |
| `DUPLICATE_ROW` | warning | The whole record repeats an earlier record with the same key. |
| `INCONSISTENT_ATTRIBUTE` | warning | The same identifier has different values for an attribute. |
| `INSUFFICIENT_PERIODS` | info | Fewer reporting periods than the minimum needed for trends. |
| `LOOKS_LIKE_DATE_UNMAPPED` | info | An unmapped column looks like a date. Suggestion only; mapping is unchanged. |
| `MAPPING_NOT_CONFIRMED` | warning | A column's mapping needs confirmation, so dependent checks are blocked. |
| `NO_TIME_DIMENSION` | info | No valid date field, so trends over time are unavailable. |
| `NULL_REQUIRED` | warning | A required value is missing. It is never treated as zero. |
| `OUTLIER` | info | The value is unusually high or low against the whole dataset. Flag only. |
| `PERIOD_GAP` | warning | An entity is missing one or more periods between its first and last period. |
| `RANGE_VIOLATION` | warning | The value is outside the allowed range or not a whole number. |
| `TYPE_MISMATCH` | warning | The value does not match the field's expected type. |
| `UNIT_NOT_DECLARED` | warning | A field that needs a unit has no unit in its header or run options. |
| `ZERO_VALUE` | info | The value is a genuine zero. It is kept and not treated as missing. |

Messages carry row numbers and field names only. Values of identifier, name and sensitive fields are never repeated.
