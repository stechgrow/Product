import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.api.routes.mapping import get_semantic_matcher
from app.main import app
from app.repositories import datasets
from app.services.matching import SemanticCandidate


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(datasets, "STORAGE_DIR", tmp_path / "datasets")
    catalog = tmp_path / "fields.json"
    catalog.write_text(json.dumps({
        "version": "test-library-v1",
        "sub_sector_ids": ["startups", "retail"],
        "fields": [
            {"field_code": "employees", "display_name": "Employee Count", "data_type": "integer",
             "aliases": [{"name": "FTE count", "sub_sector_ids": ["startups"]}]},
            {"field_code": "revenue", "display_name": "Annual Revenue", "data_type": "number",
             "unit": "lakh", "currency": "INR",
             "aliases": [{"name": "Annual_Revenue_INR_Lakh"}, {"name": "Sales"}]},
            {"field_code": "order_value", "display_name": "Order Value", "data_type": "number",
             "aliases": [{"name": "Sales"}]},
            {"field_code": "name", "display_name": "Company Name", "data_type": "string"},
            {"field_code": "report_date", "display_name": "Report Date", "data_type": "date"},
            {"field_code": "sku", "display_name": "Retail SKU", "data_type": "string",
             "sub_sector_ids": ["retail"], "aliases": [{"name": "Employees"}]},
        ],
    }), encoding="utf-8")
    monkeypatch.setenv("STECHGROW_FIELD_CATALOG", str(catalog))
    with TestClient(app) as test_client:
        yield test_client


def upload(client, content):
    response = client.post("/api/datasets", files={"file": ("sample.csv", content)})
    assert response.status_code == 201
    return response.json()["dataset_id"]


def start(client, dataset_id, sub_sector="startups"):
    return client.post(f"/api/datasets/{dataset_id}/mapping-runs", json={"sub_sector_id": sub_sector})


def review(client, url, column, action, **options):
    return client.patch(f"{url}/columns/{column['column_id']}", json={
        "expected_revision": column["revision"], "action": action, **options,
    })


def columns(run):
    return {column["source_header"]: column for column in run["columns"]}


def test_mapping_priority_validation_and_context(client):
    dataset_id = upload(client, b"Employee.Count,Annual_Revenue_INR_Lakh,Sales,Mystery,report_date,Retail SKU\n"
                                b"3,40.5,50,x,ambiguous-date,123-A\n")
    response = start(client, dataset_id)
    assert response.status_code == 201
    run = response.json()
    assert run["catalog_version"] == "test-library-v1"
    assert run["mapping_completion"] == 33.33

    mapped = columns(run)
    assert mapped["Employee.Count"]["normalized_header"] == "employee_count"
    assert mapped["Employee.Count"]["match_method"] == "exact"
    assert mapped["Employee.Count"]["status"] == "auto_mapped"
    assert mapped["Annual_Revenue_INR_Lakh"]["match_method"] == "alias"
    assert mapped["Annual_Revenue_INR_Lakh"]["status"] == "auto_mapped"
    assert mapped["Sales"]["status"] == "needs_confirmation"
    assert {item["field"]["field_code"] for item in mapped["Sales"]["candidates"]} == {"revenue", "order_value"}
    assert mapped["Mystery"]["status"] == mapped["Retail SKU"]["status"] == "unmapped"
    assert mapped["Mystery"]["sample_values"] == ["x"]
    assert mapped["report_date"]["status"] == "validation_warning"
    assert mapped["report_date"]["validation_issues"] == ["Expected type date, found string."]
    options = client.get(response.headers["location"] + "/fields").json()
    assert "sku" not in {field["field_code"] for field in options}

    contextual = upload(client, b"FTE count,Employees\n3,4\n")
    retail = columns(start(client, contextual, "retail").json())
    assert retail["FTE count"]["status"] == "unmapped"
    assert retail["Employees"]["selected_field"]["field_code"] == "employees"
    startups = columns(start(client, contextual).json())
    assert all(item["status"] == "needs_confirmation" for item in startups.values())
    assert all(item["selected_field"] is None for item in startups.values())


def test_manual_decisions_persist_and_preserve_audit_history(client, monkeypatch):
    dataset_id = upload(client, b"Sales,Unknown,employees,Report Date\n5,Example,8,unknown\n")
    response = start(client, dataset_id)
    url = response.headers["location"]
    mapped = columns(response.json())

    ambiguous = review(client, url, mapped["Sales"], "approve")
    assert ambiguous.status_code == 422
    assert ambiguous.json()["detail"]["code"] == "ambiguous_mapping"

    approved = review(client, url, mapped["Sales"], "approve", field_code="order_value")
    assert approved.status_code == 200
    assert columns(approved.json())["Sales"]["status"] == "approved"
    assert columns(approved.json())["Sales"]["selected_field"]["field_code"] == "order_value"
    assert approved.json()["mapping_completion"] == 50

    conflict = review(client, url, mapped["Unknown"], "override", field_code="order_value")
    assert conflict.status_code == 409
    assert conflict.json()["detail"]["code"] == "field_already_mapped"
    corrected = review(client, url, mapped["Unknown"], "override", field_code="name", note="Confirmed")
    assert corrected.status_code == 200
    assert columns(corrected.json())["Unknown"]["match_method"] == "manual"
    assert corrected.json()["mapping_completion"] == 75

    stale = review(client, url, mapped["Unknown"], "reject")
    assert stale.status_code == 409
    assert stale.json()["detail"]["code"] == "mapping_revision_conflict"
    skipped = review(client, url, mapped["employees"], "skip")
    assert columns(skipped.json())["employees"]["status"] == "unmapped"
    rejected = review(client, url, mapped["Report Date"], "reject")
    assert columns(rejected.json())["Report Date"]["status"] == "rejected"
    assert rejected.json()["mapping_completion"] == 50

    monkeypatch.delenv("STECHGROW_FIELD_CATALOG")
    repeated = start(client, dataset_id)
    assert repeated.status_code == 200
    assert repeated.json() == rejected.json()
    assert client.get(url).json() == repeated.json()
    assert client.get(f"/api/datasets/{dataset_id}/mapping-runs?sub_sector_id=startups").json() == repeated.json()
    events = client.get(url + "/decisions").json()
    assert [event["action"] for event in events] == ["approve", "override", "skip", "reject"]
    assert events[1]["note"] == "Confirmed"
    assert events[2]["previous_field_code"] == "employees"
    assert events[2]["field_code"] is None


def test_profile_change_keeps_history_and_blocks_old_review(client):
    dataset_id = upload(client, b"employees\n5\n")
    created = start(client, dataset_id)
    run = created.json()
    url = created.headers["location"]
    source = run["columns"][0]
    changed = client.patch(f"/api/datasets/{dataset_id}/profile", json={"header_row_number": 2})
    assert changed.status_code == 200
    old_run = client.get(url).json()
    assert old_run["is_current"] is False
    assert old_run["mapping_completion"] == 0
    assert not old_run["columns"][0]["eligible_for_use"]
    rejected = review(client, url, source, "reject")
    assert rejected.status_code == 409
    assert rejected.json()["detail"]["code"] == "stale_mapping_run"
    newer = start(client, dataset_id)
    assert newer.status_code == 201
    assert newer.json()["mapping_run_id"] != run["mapping_run_id"]
    assert newer.json()["is_current"] is True


def test_semantic_adapter_only_suggests_allowed_fields_for_review(client):
    calls = []

    def semantic(column, sub_sector_id, fields):
        calls.append((column.name, column.sample_values, sub_sector_id))
        return [
            SemanticCandidate("sku", 0.99, "This field is out of scope."),
            SemanticCandidate("name", 0.87, "The sample resembles an organization name."),
        ]

    app.dependency_overrides[get_semantic_matcher] = lambda: semantic
    try:
        dataset_id = upload(client, b"Organization,employees\nExample,8\n")
        mapped = columns(start(client, dataset_id).json())
    finally:
        app.dependency_overrides.pop(get_semantic_matcher, None)
    assert calls == [("Organization", ["Example"], "startups")]
    organization = mapped["Organization"]
    assert organization["status"] == "needs_confirmation"
    assert organization["suggested_field"]["field_code"] == "name"
    assert organization["match_method"] == "semantic"
    assert organization["confidence"] == 0.87
    assert organization["selected_field"] is None
    assert not organization["eligible_for_use"]


def test_catalog_missing_and_invalid_requests(client, monkeypatch):
    dataset_id = upload(client, b"employees\n5\n")
    unknown = start(client, dataset_id, "unlisted")
    assert unknown.status_code == 422
    assert unknown.json()["detail"]["code"] == "unknown_sub_sector"
    monkeypatch.delenv("STECHGROW_FIELD_CATALOG")
    missing = start(client, dataset_id)
    assert missing.status_code == 503
    assert missing.json()["detail"]["code"] == "catalog_unavailable"
    assert client.get("/api/mapping-runs/missing").status_code == 404


def test_concurrent_reviews_cannot_assign_the_same_field_twice(client):
    dataset_id = upload(client, b"First,Second\nAlpha,Beta\n")
    response = start(client, dataset_id)
    url = response.headers["location"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        reviews = [
            pool.submit(review, client, url, column, "override", field_code="name")
            for column in response.json()["columns"]
        ]
        results = [item.result(timeout=10) for item in reviews]
    assert sorted(result.status_code for result in results) == [200, 409]
    assert len(client.get(url + "/decisions").json()) == 1
    assert client.get(url).json()["mapping_completion"] == 50
