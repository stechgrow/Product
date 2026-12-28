"""HTTP API tests using FastAPI TestClient against validation_eda.api.app.create_app.

Exercises every endpoint listed in docs/endpoint_to_screen.md, verifies envelope keys,
strict JSON (no NaN/Infinity), auth/tenant isolation, error states (403/404/409/422),
FastAPI RequestValidationError wrapping, and exact parity with mocks/*.json.
"""
import json
import math
import os
import unittest
from typing import Optional

import pandas as pd
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient

from tests.helpers import ROOT, library, registry
from validation_eda.adapters.auth import AuthContext
from validation_eda.adapters.dev_mapper import map_headers
from validation_eda.adapters.repositories import (DatasetRecord, InMemoryDatasetRepository,
                                                  InMemoryResultRepository)
from validation_eda.api.app import create_app, mount, register_handlers
from validation_eda.jobs.tasks import InlineJobRunner
from validation_eda.service import ValidationEdaService

SD = os.path.join(ROOT, "sample_data")
MOCKS = os.path.join(ROOT, "mocks")
ENVELOPE_KEYS = {"status", "reason_code", "reason", "data", "meta", "warnings", "recommendations"}
OPTS = {"as_of": "2026-12-18"}

ADMIN_HEADERS = {"X-Tenant": "t1", "X-Role": "admin"}
ANALYST_HEADERS = {"X-Tenant": "t1", "X-Role": "analyst"}
VIEWER_HEADERS = {"X-Tenant": "t1", "X-Role": "viewer"}
OTHER_HEADERS = {"X-Tenant": "t2", "X-Role": "admin"}
UNKNOWN_ROLE_HEADERS = {"X-Tenant": "t1", "X-Role": "intern"}


def header_auth(x_tenant: Optional[str] = Header(default=""), x_role: Optional[str] = Header(default="")):
    return AuthContext(tenant_id=x_tenant or "", user_id="test-user", role=x_role or "")


def _rec(ds_id: str, df: pd.DataFrame, sub: str, tenant: str = "t1") -> DatasetRecord:
    cfg = registry().get(sub)
    return DatasetRecord(ds_id, tenant, sub, df, map_headers(list(df.columns), cfg))


def _make_app():
    saas = pd.read_csv(os.path.join(SD, "saas_company_monthly.csv"), dtype=str, keep_default_na=False)
    nbfc = pd.read_csv(os.path.join(SD, "nbfc_customers.csv"), dtype=str, keep_default_na=False)
    short = saas[saas["Reporting Date"].isin(["30/06/2026", "31/07/2026"])]
    ids_only = saas[["Startup ID", "Startup Name"]]

    ds = InMemoryDatasetRepository()
    for r in (
        _rec("saas", saas, "saas_startups"),
        _rec("nbfc", nbfc, "nbfcs"),
        _rec("short", short, "saas_startups"),
        _rec("idsonly", ids_only, "saas_startups"),
        _rec("empty", pd.DataFrame(columns=["Startup ID", "Reporting Date"]), "saas_startups"),
    ):
        ds.add(r)

    results = InMemoryResultRepository()
    service = ValidationEdaService(ds, results, registry(), library(), InlineJobRunner())
    app = create_app(service, header_auth)
    return app, service


def _reject_nan(constant: str):
    raise AssertionError(f"Non-standard JSON constant found: {constant}")


def _assert_no_nan(obj):
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            raise AssertionError(f"Invalid float found: {obj}")
    elif isinstance(obj, dict):
        for v in obj.values():
            _assert_no_nan(v)
    elif isinstance(obj, list):
        for v in obj:
            _assert_no_nan(v)


def _normalize(obj):
    """Replace only volatile per-run fields so responses can be compared strictly to mocks/*.json."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in ("generated_at", "created_at", "finished_at") and isinstance(v, str):
                out[k] = "<TS>"
            elif k == "job_id" and isinstance(v, str):
                out[k] = "<JOB_ID>"
            else:
                out[k] = _normalize(v)
        return out
    if isinstance(obj, list):
        return [_normalize(v) for v in obj]
    return obj


class ApiTestBase(unittest.TestCase):
    def setUp(self):
        self.app, self.service = _make_app()
        self.client = TestClient(self.app)

    def _parse_and_check(self, resp):
        body = json.loads(resp.text, parse_constant=_reject_nan)
        _assert_no_nan(body)
        self.assertIsInstance(body, dict)
        self.assertEqual(set(body.keys()), ENVELOPE_KEYS, f"Unexpected envelope keys: {body.keys()}")
        return body

    def _assert_matches_mock(self, resp, mock_name: str):
        body = self._parse_and_check(resp)
        with open(os.path.join(MOCKS, mock_name + ".json"), encoding="utf-8") as fh:
            expected = json.load(fh)
        self.assertEqual(resp.status_code, expected["http_status"], f"{mock_name}: status mismatch")
        self.assertEqual(_normalize(body), _normalize(expected["body"]), f"{mock_name}: body mismatch")
        return body

    def _run_job(self, dataset_id: str = "saas", headers=None) -> str:
        resp = self.client.post(f"/validation/jobs/{dataset_id}/run", json=OPTS, headers=headers or ADMIN_HEADERS)
        body = self._parse_and_check(resp)
        self.assertEqual(resp.status_code, 202, body)
        return body["data"]["job_id"]


class ApiEndpointTests(ApiTestBase):
    def test_validation_lifecycle_and_mocks(self):
        # 409 before validation has run
        self._assert_matches_mock(
            self.client.get("/analysis/saas/summary", headers=ADMIN_HEADERS),
            "analysis_summary.validation_required_409",
        )

        # POST /validation/jobs/{dataset_id}/run -> 202 + job_id
        run_resp = self.client.post("/validation/jobs/saas/run", json=OPTS, headers=ADMIN_HEADERS)
        run_body = self._assert_matches_mock(run_resp, "validation_run.accepted_202")
        job_id = run_body["data"]["job_id"]
        self.assertTrue(job_id)

        # GET /validation/jobs/{job_id}/status
        self._assert_matches_mock(
            self.client.get(f"/validation/jobs/{job_id}/status", headers=ADMIN_HEADERS),
            "validation_status.done",
        )

        # GET /validation/jobs/{job_id}/issues (pagination & filters)
        self._assert_matches_mock(
            self.client.get(f"/validation/jobs/{job_id}/issues", params={"page": 1, "page_size": 8},
                            headers=ADMIN_HEADERS),
            "validation_issues.page1",
        )
        self._assert_matches_mock(
            self.client.get(f"/validation/jobs/{job_id}/issues", params={"code": "DUPLICATE_ROW"},
                            headers=ADMIN_HEADERS),
            "validation_issues.filtered_duplicates",
        )
        sev_resp = self.client.get(f"/validation/jobs/{job_id}/issues", params={"severity": "error"},
                                   headers=ADMIN_HEADERS)
        sev_body = self._parse_and_check(sev_resp)
        self.assertEqual(sev_resp.status_code, 200)
        self.assertTrue(all(i["severity"] == "error" for i in sev_body["data"]["issues"]))

        field_resp = self.client.get(f"/validation/jobs/{job_id}/issues", params={"field": "revenue_amount"},
                                     headers=ADMIN_HEADERS)
        field_body = self._parse_and_check(field_resp)
        self.assertEqual(field_resp.status_code, 200)
        self.assertTrue(len(field_body["data"]["issues"]) > 0)
        self.assertTrue(all(i["field"] == "revenue_amount" for i in field_body["data"]["issues"]))

        # GET /validation/jobs/{job_id}/quality-score
        self._assert_matches_mock(
            self.client.get(f"/validation/jobs/{job_id}/quality-score", headers=ADMIN_HEADERS),
            "validation_quality_score.available",
        )

        # GET /validation/jobs/{job_id}/kpi-readiness
        self._assert_matches_mock(
            self.client.get(f"/validation/jobs/{job_id}/kpi-readiness", headers=ADMIN_HEADERS),
            "validation_kpi_readiness.available",
        )

    def test_eda_and_analysis_endpoints_match_mocks(self):
        self._run_job("saas")

        self._assert_matches_mock(
            self.client.get("/eda/saas/overview", headers=ADMIN_HEADERS),
            "eda_overview.available",
        )
        self._assert_matches_mock(
            self.client.get("/eda/saas/distribution", params={"column": "revenue_amount", "bins": 8},
                            headers=ADMIN_HEADERS),
            "eda_distribution.numeric",
        )
        self._assert_matches_mock(
            self.client.get("/eda/saas/distribution", params={"column": "funding_stage"},
                            headers=ADMIN_HEADERS),
            "eda_distribution.category",
        )
        self._assert_matches_mock(
            self.client.get("/eda/saas/correlations", headers=ADMIN_HEADERS),
            "eda_correlations.available",
        )
        self._assert_matches_mock(
            self.client.get("/eda/saas/automated", headers=ADMIN_HEADERS),
            "eda_automated.available",
        )
        self._assert_matches_mock(
            self.client.get("/eda/saas/automated/status", headers=ADMIN_HEADERS),
            "eda_automated_status.done",
        )
        self._assert_matches_mock(
            self.client.get("/analysis/saas/summary", params={"page_size": 5}, headers=ADMIN_HEADERS),
            "analysis_summary.available_with_warnings",
        )

    def test_analysis_states_and_nbfc_match_mocks(self):
        self._run_job("short")
        self._assert_matches_mock(
            self.client.get("/analysis/short/summary", params={"page_size": 3}, headers=ADMIN_HEADERS),
            "analysis_summary.insufficient_trend",
        )

        self._run_job("idsonly")
        self._assert_matches_mock(
            self.client.get("/analysis/idsonly/summary", headers=ADMIN_HEADERS),
            "analysis_summary.unavailable_no_numeric",
        )

        empty_job = self._run_job("empty")
        self._assert_matches_mock(
            self.client.get(f"/validation/jobs/{empty_job}/issues", headers=ADMIN_HEADERS),
            "validation_issues.empty_dataset",
        )

        self._run_job("nbfc")
        self._assert_matches_mock(
            self.client.get("/analysis/nbfc/summary", headers=ADMIN_HEADERS),
            "nbfc_analysis_summary.available",
        )

    def test_eda_automated_status_before_run(self):
        resp = self.client.get("/eda/saas/automated/status", headers=ADMIN_HEADERS)
        body = self._parse_and_check(resp)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(body["data"]["job_status"], "not_started")

    def test_analysis_summary_sort_and_pagination(self):
        self._run_job("saas")
        resp = self.client.get("/analysis/saas/summary",
                               params={"page": 2, "page_size": 5, "sort_key": "revenue_amount", "direction": "asc"},
                               headers=ADMIN_HEADERS)
        body = self._parse_and_check(resp)
        self.assertEqual(resp.status_code, 200)
        table = body["data"]["table"]
        self.assertEqual(table["pagination"]["page"], 2)
        self.assertEqual(table["pagination"]["page_size"], 5)
        self.assertEqual(table["sort"], {"key": "revenue_amount", "direction": "asc"})

    def test_analyst_can_run_validation(self):
        job_id = self._run_job("saas", headers=ANALYST_HEADERS)
        self.assertTrue(job_id)

    def test_run_validation_without_body(self):
        resp = self.client.post("/validation/jobs/saas/run", headers=ADMIN_HEADERS)
        body = self._parse_and_check(resp)
        self.assertEqual(resp.status_code, 202)
        self.assertTrue(body["data"]["job_id"])


class ApiErrorAndSecurityTests(ApiTestBase):
    def test_403_viewer_starting_validation_and_can_read(self):
        resp = self.client.post("/validation/jobs/saas/run", json=OPTS, headers=VIEWER_HEADERS)
        self._assert_matches_mock(resp, "error.forbidden_403")

        job_id = self._run_job("saas")
        for url in (
            f"/validation/jobs/{job_id}/status",
            f"/validation/jobs/{job_id}/issues",
            f"/validation/jobs/{job_id}/quality-score",
            f"/validation/jobs/{job_id}/kpi-readiness",
            "/eda/saas/overview",
            "/eda/saas/distribution?column=revenue_amount",
            "/eda/saas/correlations",
            "/eda/saas/automated",
            "/eda/saas/automated/status",
            "/analysis/saas/summary",
        ):
            r = self.client.get(url, headers=VIEWER_HEADERS)
            self._parse_and_check(r)
            self.assertEqual(r.status_code, 200, url)

    def test_403_unknown_role_everywhere(self):
        job_id = self._run_job("saas")
        self._assert_matches_mock(
            self.client.post("/validation/jobs/saas/run", json=OPTS, headers=UNKNOWN_ROLE_HEADERS),
            "error.forbidden_403",
        )
        for url in (
            f"/validation/jobs/{job_id}/status",
            f"/validation/jobs/{job_id}/issues",
            f"/validation/jobs/{job_id}/quality-score",
            f"/validation/jobs/{job_id}/kpi-readiness",
            "/eda/saas/overview",
            "/eda/saas/distribution?column=revenue_amount",
            "/eda/saas/correlations",
            "/eda/saas/automated",
            "/eda/saas/automated/status",
            "/analysis/saas/summary",
        ):
            r = self.client.get(url, headers=UNKNOWN_ROLE_HEADERS)
            self._assert_matches_mock(r, "error.forbidden_403")

    def test_404_other_tenant_matches_missing_id_body(self):
        job_id = self._run_job("saas")

        missing_ds_body = _normalize(self._assert_matches_mock(
            self.client.get("/eda/no_such_dataset/overview", headers=ADMIN_HEADERS),
            "error.not_found_404",
        ))
        missing_job_body = _normalize(self._assert_matches_mock(
            self.client.get("/validation/jobs/no_such_job/status", headers=ADMIN_HEADERS),
            "error.not_found_404",
        ))
        self.assertEqual(missing_ds_body, missing_job_body)

        # Other tenant accessing tenant t1's dataset via POST
        r = self.client.post("/validation/jobs/saas/run", json=OPTS, headers=OTHER_HEADERS)
        self.assertEqual(r.status_code, 404)
        self.assertEqual(_normalize(self._parse_and_check(r)), missing_ds_body)

        # Other tenant accessing tenant t1's job and dataset via GET
        for url in (
            f"/validation/jobs/{job_id}/status",
            f"/validation/jobs/{job_id}/issues",
            f"/validation/jobs/{job_id}/quality-score",
            f"/validation/jobs/{job_id}/kpi-readiness",
            "/eda/saas/overview",
            "/eda/saas/distribution?column=revenue_amount",
            "/eda/saas/correlations",
            "/eda/saas/automated",
            "/eda/saas/automated/status",
            "/analysis/saas/summary",
        ):
            r = self.client.get(url, headers=OTHER_HEADERS)
            self.assertEqual(r.status_code, 404, url)
            self.assertEqual(_normalize(self._parse_and_check(r)), missing_job_body, url)

    def test_409_validation_not_run(self):
        for url in (
            "/eda/saas/overview",
            "/eda/saas/distribution?column=revenue_amount",
            "/eda/saas/correlations",
            "/eda/saas/automated",
            "/analysis/saas/summary",
        ):
            r = self.client.get(url, headers=ADMIN_HEADERS)
            self._assert_matches_mock(r, "analysis_summary.validation_required_409")

    def test_409_job_not_finished(self):
        queued = self.service.results.create_run("t1", "saas", {})
        self._assert_matches_mock(
            self.client.get(f"/validation/jobs/{queued.job_id}/issues", headers=ADMIN_HEADERS),
            "validation_issues.job_not_finished_409",
        )
        for url in (
            f"/validation/jobs/{queued.job_id}/quality-score",
            f"/validation/jobs/{queued.job_id}/kpi-readiness",
        ):
            r = self.client.get(url, headers=ADMIN_HEADERS)
            self._assert_matches_mock(r, "validation_issues.job_not_finished_409")

    def test_422_bad_parameters_and_unknown_column(self):
        job_id = self._run_job("saas")

        # Service-level 422s
        for params in (
            {"page": 0},
            {"page_size": 0},
            {"page_size": 999},
            {"severity": "fatal"},
        ):
            r = self.client.get(f"/validation/jobs/{job_id}/issues", params=params, headers=ADMIN_HEADERS)
            body = self._parse_and_check(r)
            self.assertEqual(r.status_code, 422, params)
            self.assertEqual((body["status"], body["reason_code"]), ("error", "INVALID_PARAMETER"))

        for bins in (0, 999):
            r = self.client.get("/eda/saas/distribution", params={"column": "revenue_amount", "bins": bins},
                                headers=ADMIN_HEADERS)
            body = self._parse_and_check(r)
            self.assertEqual(r.status_code, 422, bins)
            self.assertEqual((body["status"], body["reason_code"]), ("error", "INVALID_PARAMETER"))

        # Unknown column matches mock verbatim
        self._assert_matches_mock(
            self.client.get("/eda/saas/distribution", params={"column": "no_such_column"}, headers=ADMIN_HEADERS),
            "error.invalid_parameter_422",
        )

        # FastAPI RequestValidationError cases (type errors) wrapped in our envelope
        for url, params in (
            (f"/validation/jobs/{job_id}/issues", {"page": "abc"}),
            (f"/validation/jobs/{job_id}/issues", {"page_size": "abc"}),
            ("/eda/saas/distribution", {"column": "revenue_amount", "bins": "abc"}),
            ("/analysis/saas/summary", {"page": "abc"}),
        ):
            r = self.client.get(url, params=params, headers=ADMIN_HEADERS)
            body = self._parse_and_check(r)
            self.assertEqual(r.status_code, 422, (url, params))
            self.assertEqual(body["status"], "error")
            self.assertEqual(body["reason_code"], "INVALID_PARAMETER")
            self.assertIsNone(body["data"])
            self.assertIn("generated_at", body["meta"])
            self.assertEqual(body["warnings"], [])
            self.assertEqual(body["recommendations"], [])

    def test_mount_with_register_handlers_wraps_validation_error(self):
        host_app = FastAPI()
        register_handlers(host_app)
        host_app.include_router(mount(self.service, header_auth))
        client = TestClient(host_app)

        job_id = self._run_job("saas")
        r = client.get(f"/validation/jobs/{job_id}/issues", params={"page": "abc"}, headers=ADMIN_HEADERS)
        body = self._parse_and_check(r)
        self.assertEqual(r.status_code, 422)
        self.assertEqual((body["status"], body["reason_code"]), ("error", "INVALID_PARAMETER"))


if __name__ == "__main__":
    unittest.main()
