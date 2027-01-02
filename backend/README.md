# Stechgrow dataset upload backend

This FastAPI backend accepts CSV, XLS, XLSX, and JSON files up to 1 GB (1,000,000,000 bytes) per file. It retains the original bytes of successful uploads and stores parsed rows, dataset metadata, and the profile separately from the original.

## Run locally

From the `backend` directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app
```

The default address is `http://127.0.0.1:8000`. Open `/docs` to try the endpoints and see their schemas. Run `python -m pytest -q` from the same directory to run the tests.

## Frontend integration

| Method and path | Response |
| --- | --- |
| `POST /api/datasets/jobs` | `202 Accepted` with a queued upload job. The `Location` header gives the status URL. |
| `GET /api/datasets/jobs/{job_id}` | `200 OK` with the current job status, processing stage, progress, and any result or error. |
| `GET /api/datasets/{dataset_id}/profile` | `200 OK` with the saved profile, sheet list, and current selection. |
| `PATCH /api/datasets/{dataset_id}/profile` | `200 OK` with the updated profile after changing the sheet or header row. |
| `POST /api/datasets` | `201 Created` with the upload result once processing finishes. Existing synchronous clients can keep using this route. |
| `GET /api/datasets` | `200 OK` with an array of saved upload results. |
| `GET /api/datasets/{dataset_id}` | `200 OK` with `{"dataset_id":"…","rows":[…]}`. |
| `GET /health` | `200 OK` with `{"status":"ok"}`. |

### Upload requests

Send one file in a `multipart/form-data` field named `file`. Both upload endpoints also accept optional `sheet_index` (zero-based, Excel only) and `header_row_number` (one-based, CSV or Excel) fields. A browser sets the multipart boundary when sending `FormData`. Use the frontend's same-origin API proxy when the frontend and API run on different origins.

```powershell
curl.exe -F "file=@C:\path\to\startups.xlsx" http://127.0.0.1:8000/api/datasets/jobs
```

### Upload status and progress

Use Axios/XHR upload events for the byte-transfer percentage. After the upload receives `202`, poll the `Location` URL or construct it from the returned `job_id`. Poll about once per second until the status is `done` or `failed`. Fast jobs can pass through a stage between polls.

| Job status | Stage | `progress_percent` |
| --- | --- | --- |
| `queued` | `queued` | 0 |
| `processing` | `parsing`, `profiling`, `saving` | 15, 60, 90 respectively |
| `done` | `done` | 100 |
| `failed` | `failed` | Last reached milestone |

The processing percentage is based on completed workflow transitions and represents milestones. `updated_at` is an ISO 8601 timestamp. `result` and `error` start as `null`. A `done` job returns this `result` shape, which is also the body of a successful synchronous upload:

```json
{
  "dataset_id": "01234567-89ab-4cde-8123-0123456789ab",
  "status": "ready",
  "original_filename": "startups.xlsx",
  "format": "xlsx",
  "size_bytes": 4820,
  "row_count": 2,
  "columns": [{"name": "Annual_Revenue_INR_Lakh", "inferred_type": "integer", "null_count": 0}],
  "warnings": [],
  "uploaded_at": "2026-12-17T10:00:00Z"
}
```

Use `result.dataset_id` to retrieve the profile and normalized rows. The upload result's `ready` value represents a stored dataset. The four job status values describe processing.

### Profile and sheet selection

A profile includes `dataset_id`, `row_count`, `columns`, `warnings`, `sheets`, `selected_sheet_index`, `header_row_number`, and `last_refreshed_at`. Each sheet has an `index` and `name`. The profile's `columns` contain the original and normalized header, inferred type, missing value count and percentage, distinct count, up to five distinct sample values, numeric bounds, ISO date bounds, and unit/currency hints. For example:

```json
{
  "name": "Annual_Revenue_INR_Lakh",
  "normalized_name": "annual_revenue_inr_lakh",
  "inferred_type": "integer",
  "null_count": 0,
  "null_percentage": 0.0,
  "distinct_count": 2,
  "sample_values": [25, 50],
  "min": 25,
  "max": 50,
  "date_min": null,
  "date_max": null,
  "unit": "lakh",
  "currency": "INR"
}
```

The backend uses the active XLSX worksheet, the first XLS worksheet, and the first non-empty row by default. Date inference recognizes ISO-style dates, and unit/currency hints come from supported header tokens. For JSON, sheet and header selection fields are absent from the upload request and `null` in the profile.

To change the saved profile, send JSON such as `{"sheet_index": 1, "header_row_number": 3}` to the profile PATCH route. Changing the sheet with the header omitted detects its first non-empty row. Changing only the header uses the current sheet. The PATCH response contains the refreshed profile. Older uploads with only normalized rows can still be profiled. Re-upload them to choose a different sheet or header.

### Errors

HTTP errors return the same JSON envelope for application errors, invalid request fields, and unexpected failures:

```json
{
  "detail": {
    "code": "invalid_request",
    "message": "Field required",
    "issues": [{"loc": ["body", "file"], "msg": "Field required", "type": "missing"}]
  }
}
```

Display `detail.message` and use `detail.code` for programmatic handling. `issues` is empty when the error has no field details. Upload request errors include `413` (oversized), `415` (unsupported extension), and `422` (empty file, invalid request, or synchronous parse failure). Unknown datasets/jobs return `404`, and trying to reselect a sheet on a legacy upload whose original is unavailable returns `409`. If a queued upload fails later, the status endpoint still returns `200`. The job has `status: "failed"` and an `error` object with the same fields as `detail`.

## Local deployment limits

Run a single API worker with a writable `data/datasets` directory. The process runs ingestion in background tasks and persists the original, job state, and dataset snapshot on local disk. Jobs interrupted by a process restart report a failure on startup unless their dataset had already been saved. This MVP still needs the team's shared authorization, tenant/uploader metadata, private storage, and a durable queue before using it for shared or production data.

Parsing and profiling keep the parsed rows in memory. Memory and disk use depend on the file format and contents.

## Column mapping and manual review

Set `STECHGROW_FIELD_CATALOG` to the path of a JSON export prepared from the approved Standard Field Library before starting the API. Keep the version and field codes stable and use the same sub-sector IDs as the frontend. The API uses the following shape. The example contains one illustrative field.

```json
{
  "version": "example-v1",
  "sub_sector_ids": ["startups"],
  "fields": [
    {
      "field_code": "employee_count",
      "display_name": "Employee Count",
      "data_type": "integer",
      "sub_sector_ids": [],
      "aliases": [{"name": "Headcount", "sub_sector_ids": ["startups"]}]
    }
  ]
}
```

An empty or omitted field scope makes a field available to all configured sub-sectors. An empty or omitted alias scope makes the alias available wherever its field applies. Supported field types are `string`, `integer`, `number`, `boolean`, and `date`. Fields may specify `unit` and `currency` using the labels reported by the profiler. Starting a new run without a readable, valid catalog returns `503 catalog_unavailable`. Existing runs retain their catalog version and field options.

| Method and path | Response |
| --- | --- |
| `POST /api/datasets/{dataset_id}/mapping-runs` | Send `{"sub_sector_id":"startups"}`. Returns `201` and the created run, or `200` with the existing run for the same profile and sub-sector. |
| `GET /api/datasets/{dataset_id}/mapping-runs?sub_sector_id=startups` | Returns the current run for the selected sub-sector, or `404` if it has not been started. |
| `GET /api/mapping-runs/{run_id}` | Returns the run and every source column, including unknown columns. |
| `GET /api/mapping-runs/{run_id}/fields` | Returns the canonical fields available in that run for the manual picker. |
| `PATCH /api/mapping-runs/{run_id}/columns/{column_id}` | Records one review decision and returns the updated run. |
| `GET /api/mapping-runs/{run_id}/decisions` | Returns review events in order, including the prior and selected field, action, note, revision, and timestamp. |

Each mapping exposes `source_header`, `normalized_header`, `inferred_type`, `sample_values`, `suggested_field`, `selected_field`, `candidates`, `match_method`, `confidence`, `reason`, `validation_issues`, `eligible_for_use`, and `revision`. The candidate list includes the reasoning and validation issues for each option. Exact codes and canonical names are matched before registered aliases. A unique exact or alias match is deterministic and uses `confidence: 1.0`. Compatibility checks use the profiled type, unit, and currency. An integer source is compatible with a numeric field. When the optional semantic provider is wired in, its candidates always require review.

| Mapping status | Meaning |
| --- | --- |
| `auto_mapped` | Unique deterministic match with compatible profile evidence. |
| `needs_confirmation` | Several matches, a semantic suggestion, or more than one source column competing for the same field. |
| `validation_warning` | The profile could not establish type, unit, or currency compatibility. The mapping is blocked from downstream use. |
| `approved` | A reviewer accepted or selected a compatible field. |
| `unmapped` | No suggestion, or the reviewer skipped the column. |
| `rejected` | The reviewer explicitly rejected the mapping. |

To approve an unambiguous suggestion, send `{"action":"approve","expected_revision":0}`, using the revision returned for that column. With several candidates, include the chosen `field_code`. To select any other field from the picker, send `{"action":"override","field_code":"employee_count","expected_revision":0}`. The other actions are `skip` and `reject`. All actions accept an optional `note`. A `409 mapping_revision_conflict` means the frontend should refresh the run before submitting another decision. A canonical field can be assigned to only one source column per run.

The run includes `mapping_completion` as a percentage from 0 to 100, plus its numerator `mapped_column_count` and denominator `total_column_count`. It counts only columns with `eligible_for_use: true`. Changing the dataset profile makes previous mapping runs read-only. Their decisions remain visible, `is_current` becomes false, and the frontend can start a run for the new profile. Mapping runs and reviewer decisions use the same local single-worker storage as uploads. The team's shared authorization, approved workbook import, and semantic matching provider are integration dependencies.
