# Config guide: adding a sector or sub-sector

Rules are layered: `config/common.yaml` -> `config/sectors/<sector>.yaml` -> `config/sub_sectors/<key>.yaml`.
Later layers override earlier ones. Fields are merged by `name`. **No code change is needed to add a sub-sector.**

## Steps

1. Copy `config/sub_sectors/saas_startups.yaml` (or `nbfcs.yaml`) to a new file, for example `textile_garment.yaml`.
2. Set `key`, `name` (exactly as in the library's Industry Catalogue), and `sector` (one of `finance`, `startups`,
   `healthcare`, `manufacturing`).
3. List `fields`. Use the library's canonical field names where they exist, so KPI readiness can resolve them.
4. Set `primary_date_field`, `entity_field`, `duplicate`, `consistency` only where they apply.
5. Run `python -m unittest discover -s tests -t .` and add a small sample file with hand-written expected results.

## Field keys

| Key | Meaning |
|---|---|
| `name`, `type` | required. Types: identifier, text, category, boolean, date, money, number, integer, percentage, count |
| `label` | display name used in messages |
| `role` | identifier, name, date, measure, category, flag, text (default derived from type; use `name` for person/company names) |
| `required` | counts toward completeness and raises `NULL_REQUIRED` / `COLUMN_MISSING` |
| `min`, `max`, `allowed` | range and allowed values (validity checks) |
| `sensitive` | never echoed in details, hidden from tables |
| `aliases` | used only by the dev stand-in mapper |
| `unit`, `unit_required` | raises `UNIT_NOT_DECLARED` when no unit is found |
| `flag_zero` | genuine zeros raise an info `ZERO_VALUE` |
| `agg` | `sum` or `mean` for trends and breakdowns |
| `trend`, `outlier` | include in the default trend and in outlier detection |
| `library` | false when the field is not in the field library |

## Settings

`locale`, `dayfirst`, `flag_ambiguous_dates`, `min_date`, `allow_future_dates`, `min_periods`, `null_tokens`,
`duplicate {key, identifier_field, flag_identifier_conflict}`, `outliers {enabled, method, k, min_values}`,
`quality {weights, bands}`, `readiness {blocked_ratio}`, `analytics {top_n, correlation_min_n, default_bins, max_bins}`,
`consistency`, `recommendations`. Unknown keys are rejected so typos cannot pass silently.

## Duplicate keys

The key must match the grain of the data. `[customer_id, customer_name]` suits customer lists. For loan-level or
transaction-level data add the record identifier (for example `loan_id`) or `period`, otherwise repeat customers look
like conflicts. The special key part `period` means the month of the primary date.

## Later: customer-approved rules

`recommendations` entries are `{code, message, when_field_missing, source}`. AI-suggested rules that a customer approves
can be added as further entries with `source: customer_approved`. That feature is not built.
