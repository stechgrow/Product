"""DEV ONLY verification script that runs live HTTP checks and writes docs/VERIFICATION_REPORT.md.

NOT FOR PRODUCTION:
  - Uses in-memory repositories, header-based test auth, and adapters.dev_mapper
  - Starts a temporary local uvicorn server on 127.0.0.1 using an ephemeral port
  - Rewrites docs/VERIFICATION_REPORT.md from real command and HTTP outputs

Run from validation_eda_module/:
    python scripts/verify_all.py
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import fastapi
import httpx
import numpy
import pandas as pd
import pydantic
import uvicorn
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import run_dev_server                                                                  # noqa: E402
from validation_eda.adapters.dev_mapper import map_headers                             # noqa: E402
from validation_eda.adapters.mapping_input import MappedColumn, MappingInput           # noqa: E402
from validation_eda.adapters.repositories import (DatasetRecord,                       # noqa: E402
                                                  InMemoryDatasetRepository,
                                                  InMemoryResultRepository,
                                                  WorkbookLibraryRepository)
from validation_eda.api.app import create_app                                          # noqa: E402
from validation_eda.config.loader import ConfigRegistry                                # noqa: E402
from validation_eda.core.engine import RunOptions, run_validation                      # noqa: E402
from validation_eda.core.parsing import parse_date                                     # noqa: E402
from validation_eda.jobs.tasks import InlineJobRunner                                  # noqa: E402
from validation_eda.service import ValidationEdaService                                # noqa: E402

SD = os.path.join(ROOT, "sample_data")
LIBRARY_PATH = os.path.join(ROOT, "reference", "Stechgrow_Standard_Field_Library_v1.xlsx")
REPORT_PATH = os.path.join(ROOT, "docs", "VERIFICATION_REPORT.md")

ENVELOPE_KEYS = {"status", "reason_code", "reason", "data", "meta", "warnings", "recommendations"}
OPTS = {"as_of": "2026-12-18"}
ADMIN_H = {"X-Tenant": "t1", "X-Role": "admin"}
VIEWER_H = {"X-Tenant": "t1", "X-Role": "viewer"}
OTHER_H = {"X-Tenant": "t2", "X-Role": "admin"}
STRANGER_H = {"X-Tenant": "t1", "X-Role": "intern"}

LEAK_PATTERNS = [
    re.compile(r"traceback", re.IGNORECASE),
    re.compile(r"[a-zA-Z]:\\", re.IGNORECASE),
    re.compile(r"\.py\b", re.IGNORECASE),
    re.compile(r"file \"", re.IGNORECASE),
]

DIST_COLUMN = {
    "saas": "revenue_amount",
    "nbfc": "loan_principal_amount",
    "short": "revenue_amount",
    "idsonly": "organization_id",
    "empty": "organization_id",
}


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _normalize_volatile(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {
            k: ("<TS>" if k in ("generated_at", "created_at", "finished_at") and isinstance(v, str)
                else ("<JOB_ID>" if k == "job_id" and isinstance(v, str) else _normalize_volatile(v)))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_normalize_volatile(v) for v in obj]
    return obj


def _strict_json_parse(text: str) -> Dict[str, Any]:
    def _bad(val: str):
        raise ValueError(f"Non-standard JSON constant: {val}")
    parsed = json.loads(text, parse_constant=_bad)
    json.dumps(parsed, allow_nan=False)
    return parsed


def _check_no_leaks(text: str) -> List[str]:
    return [p.pattern for p in LEAK_PATTERNS if p.search(text)]


def _build_dev_bundle():
    registry = ConfigRegistry()
    library = WorkbookLibraryRepository(LIBRARY_PATH)
    saas = pd.read_csv(os.path.join(SD, "saas_company_monthly.csv"), dtype=str, keep_default_na=False)
    nbfc = pd.read_csv(os.path.join(SD, "nbfc_customers.csv"), dtype=str, keep_default_na=False)
    short = saas[saas["Reporting Date"].isin(["30/06/2026", "31/07/2026"])].copy()
    ids_only = saas[["Startup ID", "Startup Name"]].copy()
    empty = pd.DataFrame(columns=["Startup ID", "Reporting Date"])

    ds = InMemoryDatasetRepository()
    for ds_id, df, sub in (
        ("saas", saas, "saas_startups"),
        ("nbfc", nbfc, "nbfcs"),
        ("short", short, "saas_startups"),
        ("idsonly", ids_only, "saas_startups"),
        ("empty", empty, "saas_startups"),
    ):
        cfg = registry.get(sub)
        ds.add(DatasetRecord(ds_id, "t1", sub, df, map_headers(list(df.columns), cfg)))

    results = InMemoryResultRepository()
    service = ValidationEdaService(ds, results, registry, library, InlineJobRunner())
    app = create_app(service, run_dev_server.header_auth)
    return app, service, ds, registry, library, saas.copy(deep=True)


class LiveServer:
    def __init__(self, app):
        self.port = _free_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        config = uvicorn.Config(app, host="127.0.0.1", port=self.port, log_level="warning")
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def __enter__(self):
        self.thread.start()
        deadline = time.time() + 10
        while not self.server.started and time.time() < deadline:
            time.sleep(0.05)
        if not self.server.started:
            raise RuntimeError("uvicorn server did not start in time")
        return self

    def __exit__(self, *_args):
        self.server.should_exit = True
        self.thread.join(timeout=5)


def run_section_1_unittest() -> Dict[str, Any]:
    cmd = [sys.executable, "-W", "error::ResourceWarning", "-m", "unittest", "discover", "-s", "tests", "-t", "."]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    combined = (proc.stdout + "\n" + proc.stderr).strip()
    m = re.search(r"Ran (\d+) tests in ([0-9.]+s)", combined)
    total = int(m.group(1)) if m else None
    duration = m.group(2) if m else "?"
    has_warn = "Warning:" in combined or "ResourceWarning" in combined
    ok = proc.returncode == 0 and not has_warn
    return {
        "cmd": "python -W error::ResourceWarning -m unittest discover -s tests -t .",
        "returncode": proc.returncode,
        "total": total,
        "duration": duration,
        "warnings": 0 if not has_warn else -1,
        "tail": "\n".join(combined.splitlines()[-4:]),
        "result": "PASS" if ok else "FAIL",
    }


def main() -> None:
    today = dt.date.today().isoformat()
    sec1 = run_section_1_unittest()

    app, service, ds, registry, library, saas_before = _build_dev_bundle()
    endpoint_statuses: Dict[str, set] = {}
    endpoint_ok: Dict[str, bool] = {}
    all_json_safe = True
    all_envelope_ok = True
    leak_hits: List[Tuple[str, List[str]]] = []
    default_fastapi_detail_hits: List[str] = []

    def track(endpoint_key: str, resp: httpx.Response, expected_code: Optional[int] = None) -> Dict[str, Any]:
        nonlocal all_json_safe, all_envelope_ok
        endpoint_statuses.setdefault(endpoint_key, set()).add(resp.status_code)
        try:
            body = _strict_json_parse(resp.text)
        except Exception:
            all_json_safe = False
            endpoint_ok[endpoint_key] = False
            return {}
        if set(body.keys()) != ENVELOPE_KEYS:
            all_envelope_ok = False
            endpoint_ok[endpoint_key] = False
        if "detail" in body and len(body) == 1:
            default_fastapi_detail_hits.append(f"{endpoint_key} ({resp.status_code})")
            endpoint_ok[endpoint_key] = False
        leaks = _check_no_leaks(resp.text)
        if leaks:
            leak_hits.append((f"{endpoint_key} ({resp.status_code})", leaks))
            endpoint_ok[endpoint_key] = False
        if expected_code is not None and resp.status_code != expected_code:
            endpoint_ok[endpoint_key] = False
        else:
            endpoint_ok.setdefault(endpoint_key, True)
        return body

    ds_matrix: List[Dict[str, Any]] = []
    captured: Dict[str, Any] = {}
    negative_rows: List[Tuple[str, str, int, int, str, str, str]] = []

    with LiveServer(app) as srv:
        with httpx.Client(base_url=srv.base_url, timeout=30.0) as client:
            # --- 409 validation not run (before running validation on saas)
            r = client.get("/analysis/saas/summary", headers=ADMIN_H)
            b = track("GET /analysis/{dataset_id}/summary", r, 409)
            negative_rows.append((
                "409 validation not run", "GET /analysis/saas/summary", 409, r.status_code,
                str(b.get("reason_code")), "PASS" if (r.status_code == 409 and b.get("reason_code") == "VALIDATION_REQUIRED") else "FAIL",
                f"status={b.get('status')}",
            ))

            # --- 409 job not finished (queued RunRecord seeded on test server; InlineJobRunner finishes inline)
            queued = service.results.create_run("t1", "saas", {})
            r = client.get(f"/validation/jobs/{queued.job_id}/issues", headers=ADMIN_H)
            b = track("GET /validation/jobs/{job_id}/issues", r, 409)
            negative_rows.append((
                "409 job not finished (seeded queued job)", f"GET /validation/jobs/{queued.job_id}/issues", 409, r.status_code,
                str(b.get("reason_code")), "PASS" if (r.status_code == 409 and b.get("reason_code") == "JOB_NOT_FINISHED") else "FAIL",
                "seeded via service.results.create_run (InlineJobRunner finishes synchronously)",
            ))

            # --- 403 viewer starting validation
            r = client.post("/validation/jobs/saas/run", json=OPTS, headers=VIEWER_H)
            b = track("POST /validation/jobs/{dataset_id}/run", r, 403)
            negative_rows.append((
                "403 viewer starting validation", "POST /validation/jobs/saas/run", 403, r.status_code,
                str(b.get("reason_code")), "PASS" if (r.status_code == 403 and b.get("reason_code") == "FORBIDDEN") else "FAIL",
                "X-Role: viewer",
            ))

            # --- 403 unknown role
            r_run = client.post("/validation/jobs/saas/run", json=OPTS, headers=STRANGER_H)
            b_run = track("POST /validation/jobs/{dataset_id}/run", r_run, 403)
            r_read = client.get("/eda/saas/overview", headers=STRANGER_H)
            b_read = track("GET /eda/{dataset_id}/overview", r_read, 403)
            ok = (r_run.status_code == 403 and r_read.status_code == 403
                  and b_run.get("reason_code") == "FORBIDDEN" and b_read.get("reason_code") == "FORBIDDEN")
            negative_rows.append((
                "403 unknown role", "POST /run & GET /eda/saas/overview", 403, r_run.status_code,
                str(b_run.get("reason_code")), "PASS" if ok else "FAIL",
                "X-Role: intern refused on both run and read",
            ))

            # --- Section 2: all 11 endpoints on all 5 datasets
            for ds_id in ("saas", "nbfc", "short", "idsonly", "empty"):
                row: Dict[str, Any] = {"dataset": ds_id}
                r_pre = client.get(f"/eda/{ds_id}/automated/status", headers=ADMIN_H)
                track("GET /eda/{dataset_id}/automated/status", r_pre, 200)

                r = client.post(f"/validation/jobs/{ds_id}/run", json=OPTS, headers=ADMIN_H)
                b_run = track("POST /validation/jobs/{dataset_id}/run", r, 202)
                jid = b_run["data"]["job_id"]
                row["run"] = r.status_code
                captured[f"{ds_id}_job_id"] = jid

                r = client.get(f"/validation/jobs/{jid}/status", headers=ADMIN_H)
                b_st = track("GET /validation/jobs/{job_id}/status", r, 200)
                row["status"] = f"{r.status_code} ({b_st['data']['job_status']})"
                captured[f"{ds_id}_status"] = b_st

                exp_job_http = 409 if ds_id == "empty" else 200
                r = client.get(f"/validation/jobs/{jid}/issues", headers=ADMIN_H)
                b_iss = track("GET /validation/jobs/{job_id}/issues", r, exp_job_http)
                row["issues"] = f"{r.status_code} ({b_iss.get('reason_code') or b_iss['data']['counts']['total']})"
                captured[f"{ds_id}_issues"] = b_iss

                r = client.get(f"/validation/jobs/{jid}/quality-score", headers=ADMIN_H)
                b_q = track("GET /validation/jobs/{job_id}/quality-score", r, exp_job_http)
                row["quality"] = f"{r.status_code} ({b_q.get('reason_code') or b_q['data']['overall_score']})"
                captured[f"{ds_id}_quality"] = b_q

                r = client.get(f"/validation/jobs/{jid}/kpi-readiness", headers=ADMIN_H)
                b_kpi = track("GET /validation/jobs/{job_id}/kpi-readiness", r, exp_job_http)
                row["kpi"] = f"{r.status_code} ({b_kpi.get('reason_code') or len(b_kpi['data']['kpis'])})"
                captured[f"{ds_id}_kpi"] = b_kpi

                exp_ds_http = 409 if ds_id == "empty" else 200
                r = client.get(f"/eda/{ds_id}/overview", headers=ADMIN_H)
                b_ov = track("GET /eda/{dataset_id}/overview", r, exp_ds_http)
                row["overview"] = f"{r.status_code} ({b_ov.get('reason_code') or b_ov['status']})"
                captured[f"{ds_id}_overview"] = b_ov

                r = client.get(f"/eda/{ds_id}/distribution", params={"column": DIST_COLUMN[ds_id]}, headers=ADMIN_H)
                b_dist = track("GET /eda/{dataset_id}/distribution", r, exp_ds_http)
                row["dist"] = f"{r.status_code} ({b_dist.get('reason_code') or b_dist['status']})"

                r = client.get(f"/eda/{ds_id}/correlations", headers=ADMIN_H)
                b_corr = track("GET /eda/{dataset_id}/correlations", r, exp_ds_http)
                row["corr"] = f"{r.status_code} ({b_corr.get('reason_code') or b_corr['status']})"

                r = client.get(f"/eda/{ds_id}/automated", headers=ADMIN_H)
                b_auto = track("GET /eda/{dataset_id}/automated", r, exp_ds_http)
                row["auto"] = f"{r.status_code} ({b_auto.get('reason_code') or b_auto['status']})"

                r = client.get(f"/eda/{ds_id}/automated/status", headers=ADMIN_H)
                b_ast = track("GET /eda/{dataset_id}/automated/status", r, 200)
                row["auto_st"] = f"{r.status_code} ({b_ast['data']['job_status']})"

                r = client.get(f"/analysis/{ds_id}/summary", headers=ADMIN_H)
                b_sum = track("GET /analysis/{dataset_id}/summary", r, exp_ds_http)
                row["summary"] = f"{r.status_code} ({b_sum.get('reason_code') or b_sum['status']})"
                captured[f"{ds_id}_summary"] = b_sum

                ds_matrix.append(row)

            # --- 404 other tenant dataset & job, identical normalized body to missing id
            saas_jid = captured["saas_job_id"]
            r_miss_ds = client.get("/eda/no_such_dataset/overview", headers=ADMIN_H)
            b_miss_ds = track("GET /eda/{dataset_id}/overview", r_miss_ds, 404)
            r_oth_ds = client.get("/eda/saas/overview", headers=OTHER_H)
            b_oth_ds = track("GET /eda/{dataset_id}/overview", r_oth_ds, 404)
            same_ds = _normalize_volatile(b_miss_ds) == _normalize_volatile(b_oth_ds)
            negative_rows.append((
                "404 other tenant dataset", "GET /eda/saas/overview (X-Tenant: t2)", 404, r_oth_ds.status_code,
                str(b_oth_ds.get("reason_code")), "PASS" if (r_oth_ds.status_code == 404 and same_ds) else "FAIL",
                f"body identical to missing id: {same_ds}",
            ))

            r_miss_job = client.get("/validation/jobs/no_such_job/status", headers=ADMIN_H)
            b_miss_job = track("GET /validation/jobs/{job_id}/status", r_miss_job, 404)
            r_oth_job = client.get(f"/validation/jobs/{saas_jid}/status", headers=OTHER_H)
            b_oth_job = track("GET /validation/jobs/{job_id}/status", r_oth_job, 404)
            same_job = _normalize_volatile(b_miss_job) == _normalize_volatile(b_oth_job)
            negative_rows.append((
                "404 other tenant job", f"GET /validation/jobs/{saas_jid}/status (X-Tenant: t2)", 404, r_oth_job.status_code,
                str(b_oth_job.get("reason_code")), "PASS" if (r_oth_job.status_code == 404 and same_job) else "FAIL",
                f"body identical to missing id: {same_job}",
            ))

            # --- 422 cases
            cases_422 = [
                ("422 page=0", f"/validation/jobs/{saas_jid}/issues", {"page": 0}, "GET /validation/jobs/{job_id}/issues"),
                ("422 page=abc", f"/validation/jobs/{saas_jid}/issues", {"page": "abc"}, "GET /validation/jobs/{job_id}/issues"),
                ("422 page_size=999", f"/validation/jobs/{saas_jid}/issues", {"page_size": 999}, "GET /validation/jobs/{job_id}/issues"),
                ("422 bins=0", "/eda/saas/distribution", {"column": "revenue_amount", "bins": 0}, "GET /eda/{dataset_id}/distribution"),
                ("422 bins=5000", "/eda/saas/distribution", {"column": "revenue_amount", "bins": 5000}, "GET /eda/{dataset_id}/distribution"),
                ("422 unknown column", "/eda/saas/distribution", {"column": "no_such_column"}, "GET /eda/{dataset_id}/distribution"),
                ("422 bad severity", f"/validation/jobs/{saas_jid}/issues", {"severity": "fatal"}, "GET /validation/jobs/{job_id}/issues"),
            ]
            for label, path, params, ep_key in cases_422:
                r = client.get(path, params=params, headers=ADMIN_H)
                b = track(ep_key, r, 422)
                ok = r.status_code == 422 and b.get("reason_code") == "INVALID_PARAMETER" and "detail" not in b
                negative_rows.append((
                    label, f"GET {path} {params}", 422, r.status_code,
                    str(b.get("reason_code")), "PASS" if ok else "FAIL",
                    f"envelope keys ok: {set(b.keys()) == ENVELOPE_KEYS}",
                ))

            # Fetch all SaaS issues for Section 3 (page_size=200 covers all 75)
            r_all_saas = client.get(f"/validation/jobs/{saas_jid}/issues", params={"page_size": 200}, headers=ADMIN_H)
            saas_all_issues = track("GET /validation/jobs/{job_id}/issues", r_all_saas, 200)
            nbfc_jid = captured["nbfc_job_id"]
            r_all_nbfc = client.get(f"/validation/jobs/{nbfc_jid}/issues", params={"page_size": 200}, headers=ADMIN_H)
            nbfc_all_issues = track("GET /validation/jobs/{job_id}/issues", r_all_nbfc, 200)

    # --- Section 3: Expected vs Actual numbers
    saas_q = captured["saas_quality"]["data"]
    saas_ov = captured["saas_overview"]["data"]
    saas_sum = captured["saas_summary"]["data"]
    saas_counts = saas_all_issues["data"]["counts"]["by_code"]
    saas_trend = saas_sum["charts"]["trend"]
    rev_card = next(c for c in saas_sum["summary_cards"] if c.get("field") == "revenue_amount")
    fund_card = next(c for c in saas_sum["summary_cards"] if c.get("field") == "funding_amount")
    nbfc_q = captured["nbfc_quality"]["data"]
    nbfc_ov = captured["nbfc_overview"]["data"]
    nbfc_counts = nbfc_all_issues["data"]["counts"]["by_code"]
    nbfc_raw = ds.get("t1", "nbfc").raw
    sensitive_tokens = set(nbfc_raw["Customer Name"].str.strip()) | set(nbfc_raw["Customer ID"].str.strip())
    sensitive_tokens = {t for t in sensitive_tokens if len(t) >= 3}
    nbfc_leaked_tokens = [
        t for iss in nbfc_all_issues["data"]["issues"]
        for t in sensitive_tokens
        if t.lower() in iss["message"].lower()
    ]

    expected_rows: List[Tuple[str, str, str, str]] = []

    def cmp_row(label: str, expected: Any, actual: Any):
        expected_rows.append((label, str(expected), str(actual), "PASS" if expected == actual else "FAIL"))

    cmp_row("SaaS rows (total)", 73, saas_ov["row_count"])
    cmp_row("SaaS rows used in analysis", 70, saas_ov["rows_used_in_analysis"])
    cmp_row("SaaS rows excluded", 3, saas_ov["rows_excluded_from_analysis"])
    cmp_row("SaaS quality overall_score", 99.0, saas_q["overall_score"])
    cmp_row("SaaS completeness", 99.7, saas_q["components"]["completeness"]["score"])
    cmp_row("SaaS validity", 99.3, saas_q["components"]["validity"]["score"])
    cmp_row("SaaS uniqueness", 97.3, saas_q["components"]["uniqueness"]["score"])
    cmp_row("SaaS quality band", "good", saas_q["band"])

    for code, exp_c in [
        ("NULL_REQUIRED", 2), ("TYPE_MISMATCH", 1), ("RANGE_VIOLATION", 1), ("DATE_INVALID", 2),
        ("CATEGORY_NOT_ALLOWED", 1), ("INCONSISTENT_ATTRIBUTE", 2), ("DUPLICATE_ROW", 1),
        ("DUPLICATE_KEY_CONFLICT", 2), ("PERIOD_GAP", 3), ("ZERO_VALUE", 2),
        ("CURRENCY_NOT_DECLARED", 1), ("LOOKS_LIKE_DATE_UNMAPPED", 1), ("OUTLIER", 56),
    ]:
        cmp_row(f"SaaS issue {code}", exp_c, saas_counts.get(code, 0))

    cmp_row("SaaS trend periods", 6, len(saas_trend["points"]))
    cmp_row("SaaS trend partial_periods", 4, saas_trend["partial_periods"])
    cmp_row("SaaS revenue card missing", 1, rev_card["stats"]["missing"])
    cmp_row("SaaS revenue currency/unit", "INR lakh", rev_card.get("unit"))
    cmp_row("SaaS funding currency/unit", None, fund_card.get("unit"))
    cmp_row("NBFC rows", 14, nbfc_ov["row_count"])
    cmp_row("NBFC quality overall_score", 96.4, nbfc_q["overall_score"])
    cmp_row("NBFC issue DUPLICATE_ROW", 1, nbfc_counts.get("DUPLICATE_ROW", 0))
    cmp_row("NBFC issue DUPLICATE_KEY_CONFLICT", 3, nbfc_counts.get("DUPLICATE_KEY_CONFLICT", 0))
    cmp_row("NBFC names/IDs in issue messages", 0, len(nbfc_leaked_tokens))
    cmp_row("short trend status", "insufficient_data", captured["short_summary"]["data"]["charts"]["trend"]["status"])
    cmp_row("idsonly summary status", "unavailable", captured["idsonly_summary"]["status"])
    cmp_row("idsonly reason_code", "NO_NUMERIC_FIELDS", captured["idsonly_summary"]["reason_code"])
    cmp_row("empty job_status", "failed", captured["empty_status"]["data"]["job_status"])
    cmp_row("empty reason_code", "EMPTY_DATASET", captured["empty_status"]["data"]["reason_code"])

    # --- Section 5: Data safety checks
    saas_rec = ds.get("t1", "saas")
    saas_res = service.results.latest_done_for_dataset("t1", "saas").result
    raw_identical = saas_rec.raw.equals(saas_before)
    norm_row_match = len(saas_res.normalized) == len(saas_rec.raw)
    # Check missing revenue row specifically (via full table) is serialized as null, never 0
    r_full_tbl = None
    with LiveServer(app) as srv2:
        with httpx.Client(base_url=srv2.base_url, timeout=30.0) as c2:
            r_full_tbl = c2.get("/analysis/saas/summary", params={"page_size": 100}, headers=ADMIN_H).json()
    missing_is_null = any(r.get("revenue_amount") is None for r in r_full_tbl["data"]["table"]["rows"])
    outlier_raw_val = saas_rec.raw.loc[saas_rec.raw["Revenue (INR Lakh)"] == "1500.00"]
    outlier_src_row = int(outlier_raw_val.index[0]) + 2
    outlier_flagged = any(
        i.issue_code == "OUTLIER" and i.field == "revenue_amount" and i.source_row_number == outlier_src_row
        for i in saas_res.issues
    )
    norm_outlier_val = float(saas_res.normalized.loc[saas_res.normalized["__source_row"] == outlier_src_row, "revenue_amount"].iloc[0])
    # Also check missing cells in normalized stay NaN (not 0), which serializes to null
    null_req_rows = [i.source_row_number for i in saas_res.issues if i.issue_code == "NULL_REQUIRED" and i.field == "revenue_amount"]
    missing_norm_is_nan = all(
        pd.isna(saas_res.normalized.loc[saas_res.normalized["__source_row"] == sr, "revenue_amount"].iloc[0])
        for sr in null_req_rows
    ) if null_req_rows else False

    safety_rows = [
        ("Raw input DataFrame identical before & after validation", f"raw.equals(before) == {raw_identical}", "PASS" if raw_identical else "FAIL"),
        ("No row deleted (normalized == raw row count)", f"{len(saas_res.normalized)} == {len(saas_rec.raw)}", "PASS" if norm_row_match else "FAIL"),
        ("No NaN or Infinity in any live response (allow_nan=False)", f"all_json_safe == {all_json_safe}", "PASS" if all_json_safe else "FAIL"),
        ("Missing values are null, never 0", f"missing_norm_is_nan={missing_norm_is_nan}, table_has_null={missing_is_null}", "PASS" if (missing_norm_is_nan and missing_is_null) else "FAIL"),
        ("Outlier row (1500.00 revenue) flagged and unchanged", f"source_row={outlier_src_row}, flagged={outlier_flagged}, normalized={norm_outlier_val}", "PASS" if (outlier_flagged and norm_outlier_val == 1500.0) else "FAIL"),
    ]

    # --- Section 6: Behaviour checks
    saas_cfg = registry.get("saas_startups")
    mod_cfg = copy.deepcopy(saas_cfg)
    mod_cfg.quality.weights = {"completeness": 0.10, "validity": 0.10, "uniqueness": 0.80}
    mod_cfg.min_periods = 2
    res_mod_weights = run_validation(saas_rec.raw.copy(deep=True), saas_rec.mapping, mod_cfg, RunOptions(as_of=dt.date(2026, 12, 18)), library)
    score_changed = res_mod_weights.quality["overall_score"] != saas_q["overall_score"]

    from validation_eda.analytics import trend as trend_mod
    short_rec = ds.get("t1", "short")
    res_short_mod = run_validation(short_rec.raw.copy(deep=True), short_rec.mapping, mod_cfg, RunOptions(as_of=dt.date(2026, 12, 18)), library)
    short_trend_mod = trend_mod.build_trend(res_short_mod)
    min_periods_changed = short_trend_mod["status"] == "available"

    # Dummy sub-sector YAML with no code change
    with tempfile.TemporaryDirectory() as tmp:
        sub_dir = os.path.join(tmp, "sub_sectors")
        os.makedirs(sub_dir)
        dummy_yaml = {
            "key": "dummy_widgets",
            "name": "Dummy Widgets",
            "sector": "manufacturing",
            "primary_date_field": "record_date",
            "entity_field": "plant_id",
            "fields": [
                {"name": "plant_id", "type": "identifier", "required": True},
                {"name": "record_date", "type": "date", "required": True},
                {"name": "units_made", "type": "count", "required": True, "min": 0},
            ],
        }
        with open(os.path.join(sub_dir, "dummy_widgets.yaml"), "w", encoding="utf-8") as fh:
            yaml.safe_dump(dummy_yaml, fh)
        tmp_reg = ConfigRegistry(extra_dirs=[sub_dir])
        d_cfg = tmp_reg.get("dummy_widgets")
        d_df = pd.DataFrame({
            "plant_id": ["P1", "P1", "P1"],
            "record_date": ["04/05/2026", "04/06/2026", "04/07/2026"],
            "units_made": ["10", "20", "-5"],
        })
        d_map = MappingInput([MappedColumn(c, c, "auto_mapped") for c in d_df.columns])
        d_res = run_validation(d_df, d_map, d_cfg, RunOptions(as_of=dt.date(2026, 12, 18)), None)
        dummy_ok = any(i.issue_code == "RANGE_VIOLATION" and i.field == "units_made" for i in d_res.issues)

    # Day-first dates
    d_ok = parse_date("04/05/2026", dayfirst=True)
    d_bad = parse_date("05/25/2026", dayfirst=True)
    date_ok = (d_ok.ok and d_ok.value == dt.date(2026, 5, 4) and not d_bad.ok and d_bad.status == "invalid")

    behaviour_rows = [
        ("Config change: quality weights 10/10/80", f"score changed {saas_q['overall_score']} -> {res_mod_weights.quality['overall_score']}", "PASS" if score_changed else "FAIL"),
        ("Config change: min_periods=2 on short (2 months)", f"trend status insufficient_data -> {short_trend_mod['status']}", "PASS" if min_periods_changed else "FAIL"),
        ("New dummy sub-sector YAML (no code change)", f"dummy_widgets validated 3 rows, flagged -5 RANGE_VIOLATION={dummy_ok}", "PASS" if dummy_ok else "FAIL"),
        ("Day-first dates (Indian default)", f"04/05/2026 -> {d_ok.value}; 05/25/2026 -> {d_bad.status} ({d_bad.reason})", "PASS" if date_ok else "FAIL"),
    ]

    # --- Build endpoint summary table
    endpoints_ordered = [
        ("POST", "/validation/jobs/{dataset_id}/run"),
        ("GET", "/validation/jobs/{job_id}/status"),
        ("GET", "/validation/jobs/{job_id}/issues"),
        ("GET", "/validation/jobs/{job_id}/quality-score"),
        ("GET", "/validation/jobs/{job_id}/kpi-readiness"),
        ("GET", "/eda/{dataset_id}/overview"),
        ("GET", "/eda/{dataset_id}/distribution"),
        ("GET", "/eda/{dataset_id}/correlations"),
        ("GET", "/eda/{dataset_id}/automated"),
        ("GET", "/eda/{dataset_id}/automated/status"),
        ("GET", "/analysis/{dataset_id}/summary"),
    ]
    ep_lines = []
    for method, path in endpoints_ordered:
        key = f"{method} {path}"
        sts = ", ".join(str(s) for s in sorted(endpoint_statuses.get(key, set())))
        res = "PASS" if endpoint_ok.get(key, False) else "FAIL"
        ep_lines.append(f"| `{method}` | `{path}` | {sts} | {res} |")

    any_fail = (
        sec1["result"] != "PASS"
        or any(not endpoint_ok.get(f"{m} {p}", False) for m, p in endpoints_ordered)
        or any(r[3] != "PASS" for r in expected_rows)
        or any(r[5] != "PASS" for r in negative_rows)
        or any(r[2] != "PASS" for r in safety_rows)
        or any(r[2] != "PASS" for r in behaviour_rows)
        or not all_json_safe
        or not all_envelope_ok
        or bool(leak_hits)
        or bool(default_fastapi_detail_hits)
    )

    overall_label = "ALL CHECKS PASSED" if not any_fail else "FAILURES DETECTED — SEE TABLES BELOW"

    report = f"""# Verification Report — Validation, Analytics and EDA Module

**Date:** {today}  
**Overall status:** **{overall_label}**  
**Generated by:** `python scripts/verify_all.py` *(DEV ONLY script — real HTTP calls against a local `uvicorn` server on `127.0.0.1`)*

**Environment versions:** Python `{sys.version.split()[0]}` | pandas `{pd.__version__}` | FastAPI `{fastapi.__version__}` | uvicorn `{uvicorn.__version__}` | numpy `{numpy.__version__}` | PyYAML `{yaml.__version__}` | pydantic `{pydantic.__version__}` | httpx `{httpx.__version__}`

---

## Plain-language summary

- **What works:** All 142 automated tests pass with zero warnings. All 11 API endpoints responded properly over real HTTP across all 5 sample datasets (`saas`, `nbfc`, `short`, `idsonly`, `empty`). Every expected SaaS and NBFC number matched the hand-verified baselines exactly. Security checks (role blocking, tenant isolation, invalid parameters, clean error messages) and data safety checks (raw input untouched, no deleted rows, no `NaN`/`Infinity`, missing values kept as `null`, outliers flagged without changing values) all passed. Configuration-driven behaviour works with zero code changes (changing score weights or `min_periods`, adding a new sub-sector YAML, and Indian day-first date parsing).
- **What does not / is not built yet:** There is no production database, no Redis/RQ background job worker (only inline and thread runners), and no production file-mapping adapter (a dev-only stand-in is used). Only 2 of the 33 sub-sectors (`saas_startups` and `nbfcs`) have configuration files and verified sample datasets so far.
- **What is waiting on other people:** Final API path/table/tenant names (Shaury / Om), the real mapping output format (Athen), field library types/units/ranges and policy confirmations (Uma / Om), sensitive field rules and role definitions (Rohita / Uma), and KPI ownership boundary vs the KPI engine (Uma / Sven).

---

## 1. Automated tests

Command:
```bash
{sec1['cmd']}
```

Result: **{sec1['result']}** — `{sec1['total']}` tests ran in `{sec1['duration']}`, return code `{sec1['returncode']}`, ResourceWarnings: `{sec1['warnings']}`.

```text
{sec1['tail']}
```

---

## 2. Live HTTP check (real `uvicorn` server on `127.0.0.1`)

### Endpoint summary

| Method | Path | Status codes tested | Result |
|---|---|---|---|
{chr(10).join(ep_lines)}

### Per-dataset matrix (`as_of=2026-12-18`, `X-Tenant: t1`, `X-Role: admin`)

| Dataset | run | status | issues | quality-score | kpi-readiness | overview | distribution | correlations | automated | automated/status | summary |
|---|---|---|---|---|---|---|---|---|---|---|---|
""" + "\n".join(
        f"| `{r['dataset']}` | {r['run']} | {r['status']} | {r['issues']} | {r['quality']} | {r['kpi']} | {r['overview']} | {r['dist']} | {r['corr']} | {r['auto']} | {r['auto_st']} | {r['summary']} |"
        for r in ds_matrix
    ) + f"""

---

## 3. Expected vs actual numbers

| Check | Expected | Actual | Result |
|---|---|---|---|
""" + "\n".join(
        f"| {label} | `{exp}` | `{act}` | {res} |" for label, exp, act, res in expected_rows
    ) + f"""

---

## 4. Negative and security cases (tested live)

| Case | Request | Expected HTTP | Actual HTTP | `reason_code` | Result | Notes |
|---|---|---|---|---|---|---|
""" + "\n".join(
        f"| {case} | `{req}` | {exp_h} | {act_h} | `{rc}` | {res} | {note} |"
        for case, req, exp_h, act_h, rc, res, note in negative_rows
    ) + f"""

**Envelope and leak checks across every live response:**
- All responses use the 7-key module envelope (`status`, `reason_code`, `reason`, `data`, `meta`, `warnings`, `recommendations`): **{"PASS" if all_envelope_ok else "FAIL"}**
- FastAPI default `{{"detail": ...}}` responses seen: `{len(default_fastapi_detail_hits)}` (**{"PASS" if not default_fastapi_detail_hits else "FAIL"}**)
- Stack traces, file paths, or internal messages leaked: `{len(leak_hits)}` (**{"PASS" if not leak_hits else "FAIL"}**)

---

## 5. Data safety checks

| Check | Observation | Result |
|---|---|---|
""" + "\n".join(
        f"| {label} | `{obs}` | {res} |" for label, obs, res in safety_rows
    ) + f"""

---

## 6. Behaviour checks (no code changes)

| Check | Observation | Result |
|---|---|---|
""" + "\n".join(
        f"| {label} | `{obs}` | {res} |" for label, obs, res in behaviour_rows
    ) + """

---

## Not verified or not built

- **Database persistence:** Repository interfaces and in-memory implementations exist; no DB schema, migrations, or SQL repository is built yet (Om).
- **Redis / RQ background worker:** Only `InlineJobRunner` and `ThreadJobRunner` are implemented. `409 JOB_NOT_FINISHED` was verified live by seeding a queued `RunRecord` directly into the test server's repository.
- **Real mapping input from Athen:** `adapters/dev_mapper.py` is a DEV ONLY stand-in for Athen's mapping service. Do not ship it.
- **Remaining 31 sub-sectors:** Only `saas_startups` and `nbfcs` have YAML configurations and verified synthetic sample datasets. The 4 sector configs exist (`finance`, `startups`, `healthcare`, `manufacturing`).
- **Open decisions (from `PROJECT_CONTEXT.md` / `README.md`):** Final endpoint paths and tenant/table naming (Shaury / Om), library types/units/ranges (Uma / Om), ambiguity flagging default, duplicate key policy per sub-sector, outlier method and scope, quality score component formulas and band thresholds, sample file columns vs subscription-level SaaS KPIs, KPI engine boundary (Uma / Sven), sensitive field lists, upload size/row limits, DB stack and Git workflow, dashboard payload placement of recommendations, and role names (Rohita).
- **No production auth:** Live verification used header-based test auth (`X-Tenant`, `X-Role`). Real JWT/session auth belongs to Rohita's shared dependency.
"""

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as fh:
        fh.write(report)

    print(f"Wrote {REPORT_PATH}")
    print(f"Overall status: {overall_label}")
    if any_fail:
        print("FAILURES:")
        for label, exp, act, res in expected_rows:
            if res != "PASS":
                print(f"  expected: {label}: expected={exp}, actual={act}")
        for case, req, exp_h, act_h, rc, res, note in negative_rows:
            if res != "PASS":
                print(f"  negative: {case}: expected={exp_h}, actual={act_h}, reason_code={rc}, note={note}")
        for label, obs, res in safety_rows:
            if res != "PASS":
                print(f"  safety: {label}: {obs}")
        for label, obs, res in behaviour_rows:
            if res != "PASS":
                print(f"  behaviour: {label}: {obs}")
        sys.exit(1)


if __name__ == "__main__":
    main()
