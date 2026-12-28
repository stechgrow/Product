# Endpoint-to-screen mapping (DRAFT)

Paths are drafts until the API contract owner confirms them. Every response uses the common envelope
(`status`, `reason_code`, `reason`, `data`, `meta`, `warnings`, `recommendations`). A real example of each response and
state is in `mocks/`.

| Screen / consumer | Endpoint | Returns | Mock file |
|---|---|---|---|
| Dataset readiness, data-quality status | `POST /validation/jobs/{dataset_id}/run` then `GET /validation/jobs/{job_id}/status` | job id and status | `validation_run.accepted_202`, `validation_status.done` |
| Data-quality issues list | `GET /validation/jobs/{job_id}/issues` | paginated issues, counts by severity and code | `validation_issues.page1`, `validation_issues.filtered_duplicates` |
| Quality score panel | `GET /validation/jobs/{job_id}/quality-score` | score, three components, weights, explanation, band | `validation_quality_score.available` |
| Unavailable-KPI explanation list; KPI engine gate | `GET /validation/jobs/{job_id}/kpi-readiness` | per KPI: ready / warning / blocked with reasons | `validation_kpi_readiness.available` |
| Dashboard payload (`data_status.warnings`, recommendations) | `warnings` and `recommendations` fields on every response; quality score endpoint | warning and recommendation lists | any `analysis_summary.*` |
| Dataset exploration (EDA) | `GET /eda/{dataset_id}/overview` | counts, missing and duplicate summaries, date range | `eda_overview.available` |
| Exploratory charts | `GET /eda/{dataset_id}/distribution?column=&bins=` | histogram bins or category counts | `eda_distribution.numeric`, `eda_distribution.category` |
| Automated EDA | `GET /eda/{dataset_id}/automated` and `/automated/status` | overview, cards, distributions, correlations; real job status | `eda_automated.available`, `eda_automated_status.done` |
| Correlation heatmap | `GET /eda/{dataset_id}/correlations` | labels, matrix, pair counts | `eda_correlations.available` |
| Data analysis page | `GET /analysis/{dataset_id}/summary?page=&page_size=&sort_key=&direction=` | summary cards, trend, breakdown, distribution, sortable paginated table | `analysis_summary.available_with_warnings` |
| Charts (trend, breakdown, distribution) | the `charts` block of the analysis summary, plus the distribution endpoint | chart-ready JSON, each chart with its own status | `analysis_summary.*` |

## States the screens must handle (all have a real mock)

| State | How it appears | Mock file |
|---|---|---|
| Loading | Frontend while the request runs; for jobs, `job_status` is `queued` or `processing` | `validation_issues.job_not_finished_409` |
| Empty | `status: unavailable`, `reason_code: EMPTY_DATASET` | `validation_issues.empty_dataset` |
| Warning | `status: available` with a non-empty `warnings` list | `analysis_summary.available_with_warnings` |
| Insufficient data | A component with `status: insufficient_data` and a reason | `analysis_summary.insufficient_trend` |
| Unavailable | `status: unavailable` with `reason_code` and `recommendations` | `analysis_summary.unavailable_no_numeric`, `analysis_summary.validation_required_409` |
| Error | `status: error` | `error.forbidden_403`, `error.not_found_404`, `error.invalid_parameter_422` |

## Rules for the frontend

- Never show a value when `status` is not `available`; show the `reason`.
- Missing values are `null`, never `0`.
- `recommendations` tell the user what to add to unlock an analysis.
- Export permission (`can_export`) comes from the dashboard payload, not from these endpoints.
- Source row numbers: row 1 is the header, row 2 is the first data row.
