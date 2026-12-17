from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Event
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from app.main import app
from app.repositories import datasets
from app.services import uploads


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(datasets, "STORAGE_DIR", tmp_path)
    with TestClient(app) as test_client:
        yield test_client


def workbook_bytes():
    workbook = Workbook()
    first = workbook.active
    first.title = "Revenue"
    first.append([])
    first.append(["Annual_Revenue_INR_Lakh", "Date", "Unknown"])
    first.append([25, "2026-12-01", "x"])
    first.append([50.5, "2026-12-17"])
    first.append([None, "2026-12-10", "x"])
    second = workbook.create_sheet("Employees")
    second.append(["Company", "Employees"])
    second.append(["Example", 12])
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def test_xlsx_original_profile_and_sheet_selection(client):
    content = workbook_bytes()
    response = client.post("/api/datasets", files={"file": ("startups.xlsx", content)})
    assert response.status_code == 201
    dataset_id = response.json()["dataset_id"]
    assert datasets.source_path(dataset_id).read_bytes() == content
    url = f"/api/datasets/{dataset_id}/profile"

    profile = client.get(url).json()
    assert profile["selected_sheet_index"] == 0
    assert profile["header_row_number"] == 2
    assert profile["sheets"] == [{"index": 0, "name": "Revenue"}, {"index": 1, "name": "Employees"}]
    assert profile["columns"][0] == {
        "name": "Annual_Revenue_INR_Lakh", "normalized_name": "annual_revenue_inr_lakh",
        "inferred_type": "number", "null_count": 1, "null_percentage": 33.33,
        "distinct_count": 2, "sample_values": [25, 50.5], "min": 25, "max": 50.5,
        "date_min": None, "date_max": None, "unit": "lakh", "currency": "INR",
    }
    assert profile["columns"][1]["date_min"] == "2026-12-01"
    assert profile["columns"][1]["date_max"] == "2026-12-17"
    assert profile["columns"][2]["sample_values"] == ["x"]

    invalid = client.patch(url, json={"sheet_index": 2})
    assert invalid.status_code == 422
    assert invalid.json()["detail"]["code"] == "invalid_sheet"
    assert client.get(url).json() == profile

    selected = client.patch(url, json={"sheet_index": 1})
    assert selected.status_code == 200
    assert selected.json()["selected_sheet_index"] == 1
    assert selected.json()["row_count"] == 1
    assert client.get(f"/api/datasets/{dataset_id}").json()["rows"] == [
        {"Company": "Example", "Employees": 12},
    ]
    assert client.get("/api/datasets").json()[0]["row_count"] == 1
    assert datasets.source_path(dataset_id).read_bytes() == content


def test_job_contract_transitions_and_result(client, monkeypatch):
    snapshots = []
    save_job = datasets.save_job

    def capture(job_id, job):
        snapshots.append(job.copy())
        save_job(job_id, job)

    monkeypatch.setattr(datasets, "save_job", capture)
    response = client.post("/api/datasets/jobs", files={"file": ("sample.csv", b"name\nAda\n")})
    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    assert response.json()["progress_percent"] == 0

    job = client.get(response.headers["location"])
    assert job.headers["cache-control"] == "no-store"
    assert job.json()["status"] == "done"
    assert job.json()["progress_percent"] == 100
    assert job.json()["result"]["status"] == "ready"
    assert job.json()["error"] is None
    assert [value["stage"] for value in snapshots] == ["queued", "parsing", "profiling", "saving", "done"]
    assert [value["progress_percent"] for value in snapshots] == [0, 15, 60, 90, 100]
    dataset_id = job.json()["result"]["dataset_id"]
    assert client.get(f"/api/datasets/{dataset_id}/profile").status_code == 200


def test_async_failure_and_request_errors_share_shape(client, monkeypatch):
    bad_xlsx = client.post("/api/datasets/jobs", files={"file": ("bad.xlsx", b"bad workbook")})
    assert bad_xlsx.status_code == 202
    job = client.get(bad_xlsx.headers["location"]).json()
    assert job["status"] == "failed"
    assert job["result"] is None
    assert job["error"] == {
        "code": "validation_error", "message": "The XLSX file cannot be read.", "issues": [],
    }
    assert not datasets.source_path(job["job_id"]).exists()
    assert not client.get("/api/datasets").json()

    missing = client.post("/api/datasets/jobs")
    unsupported = client.post("/api/datasets/jobs", files={"file": ("bad.txt", b"bad")})
    empty = client.post("/api/datasets/jobs", files={"file": ("empty.csv", b"")})
    monkeypatch.setattr(uploads, "MAX_FILE_SIZE", 4)
    oversized = client.post("/api/datasets/jobs", files={"file": ("large.csv", b"abcde")})
    for response, status, code in [
        (missing, 422, "invalid_request"),
        (unsupported, 415, "unsupported_format"),
        (empty, 422, "empty_file"),
        (oversized, 413, "file_too_large"),
    ]:
        assert response.status_code == status
        assert set(response.json()["detail"]) == {"code", "message", "issues"}
        assert response.json()["detail"]["code"] == code
    assert missing.json()["detail"]["issues"][0]["loc"] == ["body", "file"]


def test_form_selection_and_header_only_profile(client):
    response = client.post(
        "/api/datasets", files={"file": ("sample.csv", b"Report title\n Date ,Units\n")},
        data={"header_row_number": "2"},
    )
    assert response.status_code == 201
    dataset_id = response.json()["dataset_id"]
    profile = client.get(f"/api/datasets/{dataset_id}/profile").json()
    assert profile["header_row_number"] == 2
    assert profile["row_count"] == 0
    assert profile["columns"][0]["name"] == " Date "
    assert profile["columns"][0]["normalized_name"] == "date"


def test_job_can_be_polled_while_processing(client, monkeypatch):
    started = Event()
    resume = Event()
    parsing = uploads.parse_dataset

    def pause_parsing(*args):
        started.set()
        if not resume.wait(timeout=10):
            raise TimeoutError("Test did not resume parsing.")
        return parsing(*args)

    monkeypatch.setattr(uploads, "parse_dataset", pause_parsing)
    with ThreadPoolExecutor() as executor:
        post = executor.submit(
            client.post, "/api/datasets/jobs", files={"file": ("sample.csv", b"name\nAda\n")},
        )
        try:
            assert started.wait(timeout=10)
            job_id = next(datasets.jobs())["job_id"]
            job = client.get(f"/api/datasets/jobs/{job_id}").json()
            assert job["status"] == "processing"
            assert job["stage"] == "parsing"
            assert job["progress_percent"] == 15
        finally:
            resume.set()
        assert post.result(timeout=10).json()["status"] == "queued"
    assert client.get(f"/api/datasets/jobs/{job_id}").json()["status"] == "done"


def test_restart_marks_unfinished_job_failed(tmp_path, monkeypatch):
    monkeypatch.setattr(datasets, "STORAGE_DIR", tmp_path)
    job_id = str(uuid4())
    uploads.queue_upload(job_id)
    datasets.source_path(job_id).write_bytes(b"name\nAda\n")
    with TestClient(app) as restarted:
        job = restarted.get(f"/api/datasets/jobs/{job_id}").json()
    assert job["status"] == "failed"
    assert job["error"]["code"] == "processing_interrupted"
    assert not datasets.source_path(job_id).exists()


def test_legacy_upload_can_be_profiled_without_an_original(client):
    dataset_id = str(uuid4())
    datasets.atomic_json(datasets.STORAGE_DIR / f"{dataset_id}.meta.json", {
        "dataset_id": dataset_id,
        "status": "ready",
        "format": "csv",
        "uploaded_at": "2026-12-17T10:00:00Z",
        "columns": [{"name": "age", "inferred_type": "integer", "null_count": 0}],
    })
    (datasets.STORAGE_DIR / f"{dataset_id}.json").write_text('[{"age":"25"}]', encoding="utf-8")
    url = f"/api/datasets/{dataset_id}/profile"
    profile = client.get(url)
    assert profile.status_code == 200
    assert profile.json()["columns"][0]["min"] == 25
    assert profile.json()["header_row_number"] is None
    invalid = client.patch(url, json={"header_row_number": 2})
    assert invalid.status_code == 409
    assert invalid.json()["detail"]["code"] == "original_unavailable"
