"""Endpoint behaviour through the service layer: tenant isolation, roles, the five screen states, error mapping."""
import json
import os
import unittest

import pandas as pd

from tests.helpers import ROOT, library, registry
from validation_eda.adapters.auth import AuthContext
from validation_eda.adapters.dev_mapper import map_headers
from validation_eda.adapters.repositories import (DatasetRecord, InMemoryDatasetRepository,
                                                  InMemoryResultRepository)
from validation_eda.jobs.tasks import InlineJobRunner
from validation_eda.service import ValidationEdaService

SD = os.path.join(ROOT, "sample_data")
ADMIN_A = AuthContext("tenant-a", "u1", "admin")
VIEWER_A = AuthContext("tenant-a", "u2", "viewer")
ADMIN_B = AuthContext("tenant-b", "u3", "admin")
STRANGER = AuthContext("tenant-a", "u4", "intern")


def record(dataset_id, tenant, csv, sub, df=None):
    cfg = registry().get(sub if sub in registry().keys() else "saas_startups")
    df = df if df is not None else pd.read_csv(os.path.join(SD, csv), dtype=str, keep_default_na=False)
    return DatasetRecord(dataset_id, tenant, sub, df, map_headers(list(df.columns), cfg))


def make_service(library_obj=None):
    ds, rs = InMemoryDatasetRepository(), InMemoryResultRepository()
    ds.add(record("saas", "tenant-a", "saas_company_monthly.csv", "saas_startups"))
    ds.add(record("nbfc", "tenant-a", "nbfc_customers.csv", "nbfcs"))
    empty = pd.DataFrame(columns=["Startup ID", "Reporting Date", "Revenue"])
    ds.add(record("empty", "tenant-a", None, "saas_startups", df=empty))
    ds.add(record("badsub", "tenant-a", "saas_company_monthly.csv", "no_such_sub_sector"))
    return ValidationEdaService(ds, rs, registry(), library_obj if library_obj is not None else library(), InlineJobRunner()), ds


class Base(unittest.TestCase):
    def setUp(self):
        self.svc, self.ds = make_service()

    def run_job(self, dataset="saas", auth=ADMIN_A, **opts):
        r = self.svc.start_validation(auth, dataset, {"as_of": "2026-12-18", **opts})
        self.assertEqual(r.http_status, 202, r.body)
        return r.body["data"]["job_id"]


class ValidationEndpointTests(Base):
    def test_run_returns_202_and_job_completes(self):
        r = self.svc.start_validation(ADMIN_A, "saas", {"as_of": "2026-12-18"})
        self.assertEqual((r.http_status, r.body["status"]), (202, "available"))
        st = self.svc.job_status(ADMIN_A, r.body["data"]["job_id"])
        self.assertEqual(st.body["data"]["job_status"], "done")

    def test_issues_pagination_and_filters(self):
        job = self.run_job()
        p1 = self.svc.issues(ADMIN_A, job, page=1, page_size=10)
        self.assertEqual(len(p1.body["data"]["issues"]), 10)
        total = p1.body["data"]["pagination"]["total_issues"]
        self.assertEqual(total, p1.body["data"]["counts"]["total"])
        only = self.svc.issues(ADMIN_A, job, severity="error")
        self.assertTrue(all(i["severity"] == "error" for i in only.body["data"]["issues"]))
        by_code = self.svc.issues(ADMIN_A, job, code="DUPLICATE_ROW")
        self.assertEqual(len(by_code.body["data"]["issues"]), 1)
        issue = by_code.body["data"]["issues"][0]
        self.assertEqual(set(issue), {"issue_code", "severity", "field", "source_row_number", "message", "affected_kpis", "details"})

    def test_quality_score_endpoint(self):
        job = self.run_job()
        q = self.svc.quality_score(ADMIN_A, job).body["data"]
        self.assertEqual(q["overall_score"], 99.0)
        self.assertEqual(set(q["components"]), {"completeness", "validity", "uniqueness"})

    def test_kpi_readiness_endpoint(self):
        job = self.run_job()
        k = self.svc.kpi_readiness(ADMIN_A, job).body["data"]["kpis"]
        self.assertTrue(any(x["kpi"] == "CAC" for x in k))

    def test_readiness_unavailable_without_library(self):
        svc, _ = make_service(library_obj=False)
        svc.library = None
        r = svc.start_validation(ADMIN_A, "saas", {"as_of": "2026-12-18"})
        out = svc.kpi_readiness(ADMIN_A, r.body["data"]["job_id"])
        self.assertEqual(out.body["reason_code"], "LIBRARY_NOT_AVAILABLE")

    def test_bad_parameters_return_422(self):
        job = self.run_job()
        for kw in ({"page": 0}, {"page_size": 0}, {"page_size": 999}, {"severity": "fatal"}):
            self.assertEqual(self.svc.issues(ADMIN_A, job, **kw).http_status, 422, kw)
        self.assertEqual(self.svc.start_validation(ADMIN_A, "saas", {"as_of": "not-a-date"}).http_status, 422)

    def test_unknown_sub_sector_config(self):
        self.assertEqual(self.svc.start_validation(ADMIN_A, "badsub").body["reason_code"], "UNKNOWN_SUB_SECTOR")


class TenantAndRoleTests(Base):
    def test_other_tenant_cannot_see_dataset_or_job(self):
        job = self.run_job()
        for resp in (self.svc.start_validation(ADMIN_B, "saas"), self.svc.job_status(ADMIN_B, job),
                     self.svc.issues(ADMIN_B, job), self.svc.quality_score(ADMIN_B, job),
                     self.svc.kpi_readiness(ADMIN_B, job), self.svc.eda_overview(ADMIN_B, "saas"),
                     self.svc.eda_distribution(ADMIN_B, "saas", "revenue_amount"), self.svc.eda_correlations(ADMIN_B, "saas"),
                     self.svc.eda_automated(ADMIN_B, "saas"), self.svc.eda_automated_status(ADMIN_B, "saas"),
                     self.svc.analysis_summary(ADMIN_B, "saas")):
            self.assertEqual((resp.http_status, resp.body["reason_code"]), (404, "NOT_FOUND"))

    def test_restricted_role_cannot_start_validation_but_can_read(self):
        self.assertEqual(self.svc.start_validation(VIEWER_A, "saas").http_status, 403)
        job = self.run_job()
        self.assertEqual(self.svc.quality_score(VIEWER_A, job).http_status, 200)
        self.assertEqual(self.svc.analysis_summary(VIEWER_A, "saas").http_status, 200)

    def test_unknown_role_is_refused_everywhere(self):
        job = self.run_job()
        for resp in (self.svc.job_status(STRANGER, job), self.svc.eda_overview(STRANGER, "saas"),
                     self.svc.analysis_summary(STRANGER, "saas"), self.svc.start_validation(STRANGER, "saas")):
            self.assertEqual((resp.http_status, resp.body["reason_code"]), (403, "FORBIDDEN"))

    def test_missing_tenant_is_refused(self):
        self.assertEqual(self.svc.job_status(AuthContext("", "u", "admin"), "x").http_status, 403)

    def test_not_found_does_not_reveal_existence(self):
        a = self.svc.eda_overview(ADMIN_B, "saas").body
        b = self.svc.eda_overview(ADMIN_B, "does-not-exist").body
        self.assertEqual((a["reason"], a["reason_code"]), (b["reason"], b["reason_code"]))


class ScreenStateTests(Base):
    def test_available(self):
        self.run_job()
        out = self.svc.analysis_summary(ADMIN_A, "saas")
        self.assertEqual((out.http_status, out.body["status"]), (200, "available"))
        self.assertEqual(set(out.body), {"status", "reason_code", "reason", "data", "meta", "warnings", "recommendations"})

    def test_warning_state_carries_warnings(self):
        self.run_job()
        out = self.svc.analysis_summary(ADMIN_A, "saas").body
        self.assertTrue(out["warnings"])
        self.assertTrue(all({"code", "severity", "field", "message"} <= set(w) for w in out["warnings"]))

    def test_unavailable_before_validation(self):
        out = self.svc.analysis_summary(ADMIN_A, "saas")
        self.assertEqual((out.http_status, out.body["status"], out.body["reason_code"]), (409, "unavailable", "VALIDATION_REQUIRED"))

    def test_job_not_finished_state(self):
        run = self.svc.results.create_run("tenant-a", "saas", {})
        out = self.svc.issues(ADMIN_A, run.job_id)
        self.assertEqual((out.http_status, out.body["reason_code"]), (409, "JOB_NOT_FINISHED"))

    def test_empty_dataset_state(self):
        job = self.run_job("empty")
        st = self.svc.job_status(ADMIN_A, job).body["data"]
        self.assertEqual((st["job_status"], st["reason_code"]), ("failed", "EMPTY_DATASET"))
        out = self.svc.issues(ADMIN_A, job)
        self.assertEqual((out.body["status"], out.body["reason_code"]), ("unavailable", "EMPTY_DATASET"))

    def test_error_state_never_leaks_internals(self):
        class Boom:
            def sub_sector_exists(self, _): raise RuntimeError("boom secret /srv/path")
        svc, _ = make_service(library_obj=Boom())
        with self.assertLogs("validation_eda.service", level="ERROR"):      # the real error is logged server-side only
            r = svc.start_validation(ADMIN_A, "saas", {"as_of": "2026-12-18"})
        out = svc.issues(ADMIN_A, r.body["data"]["job_id"])
        self.assertEqual((out.body["status"], out.body["reason_code"]), ("error", "JOB_FAILED"))
        self.assertNotIn("boom", json.dumps(out.body))
        self.assertNotIn("/srv", json.dumps(out.body))

    def test_insufficient_data_state(self):
        d = pd.read_csv(os.path.join(SD, "saas_company_monthly.csv"), dtype=str, keep_default_na=False)
        d = d[d["Reporting Date"].isin(["30/06/2026", "31/07/2026"])]
        self.ds.add(record("short", "tenant-a", None, "saas_startups", df=d))
        self.run_job("short")
        trend = self.svc.analysis_summary(ADMIN_A, "short").body["data"]["charts"]["trend"]
        self.assertEqual((trend["status"], trend["reason_code"]), ("insufficient_data", "INSUFFICIENT_PERIODS"))

    def test_recommendations_returned_when_data_missing(self):
        d = pd.read_csv(os.path.join(SD, "saas_company_monthly.csv"), dtype=str, keep_default_na=False).drop(columns=["Cash Balance (INR Lakh)"])
        self.ds.add(record("nocash", "tenant-a", None, "saas_startups", df=d))
        self.run_job("nocash")
        recs = self.svc.analysis_summary(ADMIN_A, "nocash").body["recommendations"]
        self.assertIn("ADD_COLUMN", [r["code"] for r in recs])

    def test_all_responses_are_json_safe(self):
        job = self.run_job()
        for resp in (self.svc.issues(ADMIN_A, job), self.svc.quality_score(ADMIN_A, job), self.svc.kpi_readiness(ADMIN_A, job),
                     self.svc.eda_overview(ADMIN_A, "saas"), self.svc.eda_correlations(ADMIN_A, "saas"),
                     self.svc.eda_automated(ADMIN_A, "saas"), self.svc.analysis_summary(ADMIN_A, "saas")):
            json.dumps(resp.body, allow_nan=False)


class EdaEndpointTests(Base):
    def setUp(self):
        super().setUp()
        self.run_job()

    def test_overview(self):
        d = self.svc.eda_overview(ADMIN_A, "saas").body["data"]
        self.assertEqual((d["row_count"], d["rows_used_in_analysis"], d["rows_excluded_from_analysis"]), (73, 70, 3))

    def test_distribution_ok_and_invalid(self):
        ok = self.svc.eda_distribution(ADMIN_A, "saas", "revenue_amount", 5)
        self.assertEqual(sum(b["count"] for b in ok.body["data"]["bins"]), 69)
        self.assertEqual(self.svc.eda_distribution(ADMIN_A, "saas", "nope").http_status, 422)
        self.assertEqual(self.svc.eda_distribution(ADMIN_A, "saas", None).http_status, 422)
        self.assertEqual(self.svc.eda_distribution(ADMIN_A, "saas", "revenue_amount", 0).http_status, 422)
        self.assertEqual(self.svc.eda_distribution(ADMIN_A, "saas", "revenue_amount", 5000).http_status, 422)

    def test_correlations_matrix_shape(self):
        c = self.svc.eda_correlations(ADMIN_A, "saas").body["data"]
        n = len(c["fields"])
        self.assertEqual((len(c["matrix"]), len(c["matrix"][0])), (n, n))

    def test_automated_and_status(self):
        out = self.svc.eda_automated(ADMIN_A, "saas").body
        self.assertEqual(out["status"], "available")
        self.assertIn("revenue_amount", out["data"]["distributions"])
        self.assertEqual(self.svc.eda_automated_status(ADMIN_A, "saas").body["data"]["job_status"], "done")
        self.assertEqual(self.svc.eda_automated_status(ADMIN_A, "nbfc").body["data"]["job_status"], "not_started")

    def test_analysis_summary_params(self):
        self.assertEqual(self.svc.analysis_summary(ADMIN_A, "saas", page=0).http_status, 422)
        self.assertEqual(self.svc.analysis_summary(ADMIN_A, "saas", sort_key="nope").http_status, 422)
        p = self.svc.analysis_summary(ADMIN_A, "saas", page=2, page_size=10, sort_key="revenue_amount", direction="asc")
        self.assertEqual(p.body["data"]["table"]["pagination"]["page"], 2)

    def test_sensitive_columns_absent_from_nbfc_table(self):
        self.run_job("nbfc")
        cols = [c["key"] for c in self.svc.analysis_summary(ADMIN_A, "nbfc").body["data"]["table"]["columns"]]
        self.assertNotIn("customer_id", cols); self.assertNotIn("customer_name", cols)


if __name__ == "__main__":
    unittest.main()
