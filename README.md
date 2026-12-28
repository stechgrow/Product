# StechGrow: Validation, Analytics and EDA module

One common engine that validates uploaded business data and produces chart-ready statistics for any sector and
sub-sector. **No industry logic is in the code.** Sector and sub-sector rules live in YAML configuration.
SaaS Startups is only the first test sub-sector; NBFCs is a second, different one. The four sector configs
(finance, startups, healthcare, manufacturing) exist.

> All sample data is **synthetic**. No sub-sector should be called production-ready until it has its own test data and
> verified expected outputs. Only SaaS Startups and NBFCs have them so far.

## Scope notes

- `adapters/dev_mapper.py` is a **DEV ONLY** stand-in for the mapping module (exact name and alias matching only). Do not ship it.
- No database schema/repositories or Redis/RQ worker yet: in-memory repositories plus `InlineJobRunner` and `ThreadJobRunner` are provided.
- Only two sub-sectors (`saas_startups` and `nbfcs`) have YAML configs and verified sample datasets out of the 33 sub-sectors.
- Version pins in `requirements.txt` are relaxed to match verified versions (`pandas>=2.1`, tested on `2.1.0`; `uvicorn>=0.28`, tested on `0.28.1`; `numpy>=1.26`; `PyYAML>=6.0`; `openpyxl>=3.1`; `fastapi>=0.110`; `pydantic>=2.6`).

## What is in this module

| Does | Does not do (other owners) |
|---|---|
| Validation: missing, type, range, dates (day-first, Indian), currency and units, allowed values, consistency, missing periods | Auth, workspaces, roles, audit |
| Duplicate detection (flag only, only where a key is configured) | File upload, parsing, profiling, column mapping |
| Outlier flags (whole dataset, flag only) | Database schema and migrations |
| Quality score (completeness 40 / validity 35 / uniqueness 25, configurable) with breakdown | KPI eligibility decisions and KPI calculation |
| KPI **readiness** from the field library (data health only) | Risk scores, alerts, reports, exports |
| Normalized dataset (raw never changed) | Dashboard payload assembly |
| Descriptive stats, trend, breakdown, distribution, correlations, table | Forecasting, AI insights, multi-file joins, Custom KPI Builder |
| Recommendations when data needed for an analysis is missing | Frontend |

## Quick start

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -t .                       # 142 tests
python sample_data/generate_samples.py                            # regenerate the synthetic samples + expected results
python -m validation_eda.cli validate --file sample_data/saas_company_monthly.csv \
       --sub-sector saas_startups --as-of 2026-12-18 --out report.json
python scripts/generate_mocks.py                                   # regenerate mocks/ from real output
```

## Run the Swagger UI locally

> **DEV ONLY:** `scripts/run_dev_server.py` uses in-memory repositories, header-based test auth, and `dev_mapper.py`. It binds to `127.0.0.1` only and is not for production.

```bash
python scripts/run_dev_server.py
```

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **Default headers:** `X-Tenant: t1`, `X-Role: admin` (override to test `viewer`, unknown roles, or another tenant like `t2`)
- **Preloaded datasets:** `saas`, `nbfc`, `short`, `idsonly`, `empty`

*Host-app integration note:* `create_app()` registers the module's `RequestValidationError` handler automatically (returning HTTP `422` in the standard envelope with `reason_code: INVALID_PARAMETER`). If a host FastAPI app includes the router via `mount()` instead of `create_app()`, it **must** also call `register_handlers(app)` from `validation_eda.api.app`.

## Layout

```
validation_eda/
  core/            engine.py, quality_score.py, normalizer.py, readiness.py, recommendations.py, parsing.py,
                   issues.py, envelope.py,  checks/ (null, type, range, date, currency_unit, duplicate, outlier,
                   consistency, period)
  analytics/       descriptive, trend, breakdown, distribution, correlation, table, overview, summary
  config/          common.yaml, sectors/ (4), sub_sectors/ (saas_startups, nbfcs), loader.py, schema.py
  adapters/        mapping_input.py (assumed input shape), repositories.py, auth.py, dev_mapper.py (DEV ONLY)
  jobs/            tasks.py (inline + thread runners)
  service.py       all endpoint behaviour as plain functions
  api/             FastAPI routes (thin wrappers over service.py)
  cli.py
tests/  sample_data/ (csv + expected results + reports)  mocks/  docs/  scripts/  reference/ (field library copy)
```

## How it fits with the other modules

```
mapping module --MappingInput--> run_validation() --ValidationResult--> service --> API --> frontend
                                       |-- warnings, quality, recommendations --> dashboard payload
                                       '-- kpi readiness --> KPI engine (makes the eligibility decision)
```

The engine is a pure function: `run_validation(raw_df, mapping, config, options, library) -> ValidationResult`.
The API and any worker call the same function.

## Endpoints (DRAFT paths)

| Method and path | Purpose |
|---|---|
| `POST /validation/jobs/{dataset_id}/run` | start validation, returns 202 and `job_id` |
| `GET /validation/jobs/{job_id}/status` | queued / processing / done / failed |
| `GET /validation/jobs/{job_id}/issues` | paginated issues; filters `severity`, `code`, `field` |
| `GET /validation/jobs/{job_id}/quality-score` | score and breakdown |
| `GET /validation/jobs/{job_id}/kpi-readiness` | per-KPI data readiness |
| `GET /eda/{dataset_id}/overview` | counts, missing and duplicate summaries, date range |
| `GET /eda/{dataset_id}/distribution?column=&bins=` | histogram or category counts |
| `GET /eda/{dataset_id}/correlations` | correlation matrix |
| `GET /eda/{dataset_id}/automated` and `/automated/status` | automated EDA bundle and real job status |
| `GET /analysis/{dataset_id}/summary` | cards, trend, breakdown, distribution, sortable paginated table |

Response envelope: `status` (available / unavailable / insufficient_data / error), `reason_code`, `reason`, `data`,
`meta`, `warnings`, `recommendations`. Each card, chart and table also has its own status. HTTP: 202 run, 403
forbidden, 404 not found (also for another tenant's data), 409 validation not run / job not finished or failed,
422 invalid parameter. See `docs/endpoint_to_screen.md`, `docs/issue_codes.md`, `docs/config_guide.md`, and `mocks/`.

## Rules the engine follows

- Nothing is deleted or modified. Raw input is untouched; normalized values are separate; invalid values stay invalid.
- Missing is never zero. Genuine zeros are kept and flagged as info only where configured.
- A currency is never assumed. It is read from the header, values or a user declaration, else flagged.
- Currencies and units are never combined.
- Duplicates need ALL key parts to match (for example ID **and** name). A name alone is never a duplicate. Identical
  duplicate rows count once in calculations; rows that share a key but differ are held out until reviewed. Both are
  still listed and kept.
- Outliers are flagged only, against the whole dataset. Peer-group comparison is not built (as directed).
- Trends need a valid date field and at least 3 reporting months, otherwise `insufficient_data`.
- Messages never repeat names, IDs or sensitive values.
- Statistics only. No AI model is called.

## Assumptions and open decisions (each is a config setting or interface; nothing was silently invented)

| # | Item | What was built | Confirm with |
|---|---|---|---|
| 1 | Endpoint names, path prefix, table names, tenant key | Draft paths above; repository interfaces, no tables | API / integration owner |
| 2 | Mapping and profile output format | `MappingInput` assumed shape in `adapters/mapping_input.py` | Mapping owner |
| 3 | Field types, units, ranges in the library (all say "infer") | Types are defined in each sub-sector YAML | Team lead |
| 4 | Ambiguous dates | Day-first, no ambiguity flag. `flag_ambiguous_dates: true` flags them instead | Team lead |
| 5 | Duplicate key per sub-sector and treatment | Keys in config (SaaS: startup + month; NBFC: customer ID + name); flag only | Team lead |
| 6 | Outlier method and whether it is in scope now | Whole-dataset IQR, k=1.5, min 8 values, switchable | Team lead |
| 7 | Score component definitions and band thresholds | See `core/quality_score.py`; bands 90 / 70 | Team lead |
| 8 | Minimum history | 3 months (stated by the team lead) | confirmed |
| 9 | Sample columns | Startup-by-month grain with the 10 pilot columns plus SaaS fields. **No customer/subscription-level file.** | Team lead |
| 10 | Which KPI-related items belong here vs the KPI engine | Readiness only here | Team lead |
| 11 | Sensitive fields per sector | `sensitive: true` in config (customer and patient fields); hidden from tables, never echoed | Security owner |
| 12 | Upload size and row limits | None enforced here | Team lead |
| 13 | Database stack, Git workflow | Not assumed | Team lead |
| 14 | Where recommendations sit in the dashboard payload | In every envelope | Integration owner |
| 15 | Roles | admin / analyst / viewer assumed in `adapters/auth.py`. Viewers read; admin and analyst run validation | Auth owner |
| 16 | Revenue and expense minimum 0 in the SaaS config | Set to 0 (proposed). Negative values are flagged | Team lead |

## What was NOT done or NOT tested (read this)

- **FastAPI routes (`api/`) are tested with `TestClient` (`tests/test_api.py`) and were run on a local dev server (`scripts/run_dev_server.py`).** Paths, request models, and response codes are still drafts pending the API contract.
- **No Redis/RQ worker.** Only inline and thread runners exist. Production needs a runner that enqueues
  `ValidationEdaService._execute(job_id, tenant_id)` and an `ResultRepository` backed by the database.
- **No database code.** Repositories are interfaces plus in-memory versions. `WorkbookLibraryRepository` reads the
  library workbook directly until the library tables are seeded.
- `adapters/dev_mapper.py` is a stand-in for the mapping module (exact name and alias only). Do not ship it.
- Large files: parsing loops per cell in Python. Fine for tens of thousands of rows; profile before relying on it for
  much more.
- Library gaps (about 30 KPI required fields not defined for their sub-sector, 8 helper fields excluded from the
  import) mean some KPI readiness results say "cannot resolve". That is reported, never guessed.
- Whole-dataset outlier flags also flag the large Series B companies in the SaaS sample. That is the expected cost of not
  comparing within groups, and it is listed in `sample_data/saas_company_monthly_expected.json`.
- The earlier hand-written `analysis_summary_mock.json` shared with the team is superseded by
  `mocks/analysis_summary.available_with_warnings.json`, which is real output. Real responses add
  `entities_expected / entities_reporting / complete` on trend points, `partial_periods`, `aggregation`, and a
  `source_row` per table row.

## Tests

142 `unittest` tests (also run under pytest): parsing, every check, quality score (hand-calculated), config
validation and "new sub-sector with no code change", analytics (hand-checkable values, insufficient data, no NaN in JSON),
the two sample datasets against hand-derived expected results, tenant isolation and role checks on every endpoint,
each screen state with a real response, and FastAPI HTTP route tests via `TestClient` (envelope, strict JSON, mock parity,
and `RequestValidationError` wrapping).
