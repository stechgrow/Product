"""Generates mock responses from the REAL service output, so mock shape == real shape.

    python scripts/generate_mocks.py        ->  mocks/*.json   (each file: {"http_status": ..., "body": {...}})

Timestamps (generated_at) are real run times; the frontend should ignore their value.
"""
import json
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tests.helpers import library, registry                                       # noqa: E402
from validation_eda.adapters.auth import AuthContext                                # noqa: E402
from validation_eda.adapters.dev_mapper import map_headers                          # noqa: E402
from validation_eda.adapters.repositories import (DatasetRecord, InMemoryDatasetRepository,  # noqa: E402
                                                  InMemoryResultRepository)
from validation_eda.service import ValidationEdaService                              # noqa: E402

OUT = os.path.join(ROOT, "mocks")
SD = os.path.join(ROOT, "sample_data")
ADMIN, VIEWER, OTHER = AuthContext("t1", "u1", "admin"), AuthContext("t1", "u2", "viewer"), AuthContext("t2", "u3", "admin")
OPTS = {"as_of": "2026-12-18"}


def rec(ds_id, df, sub, tenant="t1"):
    cfg = registry().get(sub)
    return DatasetRecord(ds_id, tenant, sub, df, map_headers(list(df.columns), cfg))


def save(name, resp):
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as fh:
        json.dump({"http_status": resp.http_status, "body": resp.body}, fh, indent=2, ensure_ascii=False)
    print("wrote", name)


def main():
    os.makedirs(OUT, exist_ok=True)
    saas = pd.read_csv(os.path.join(SD, "saas_company_monthly.csv"), dtype=str, keep_default_na=False)
    nbfc = pd.read_csv(os.path.join(SD, "nbfc_customers.csv"), dtype=str, keep_default_na=False)
    short = saas[saas["Reporting Date"].isin(["30/06/2026", "31/07/2026"])]
    ids_only = saas[["Startup ID", "Startup Name"]]
    ds = InMemoryDatasetRepository()
    for r in (rec("saas", saas, "saas_startups"), rec("nbfc", nbfc, "nbfcs"), rec("short", short, "saas_startups"),
              rec("idsonly", ids_only, "saas_startups"),
              rec("empty", pd.DataFrame(columns=["Startup ID", "Reporting Date"]), "saas_startups")):
        ds.add(r)
    svc = ValidationEdaService(ds, InMemoryResultRepository(), registry(), library())

    save("analysis_summary.validation_required_409", svc.analysis_summary(ADMIN, "saas"))
    job = svc.start_validation(ADMIN, "saas", OPTS)
    save("validation_run.accepted_202", job)
    jid = job.body["data"]["job_id"]
    save("validation_status.done", svc.job_status(ADMIN, jid))
    save("validation_issues.page1", svc.issues(ADMIN, jid, page=1, page_size=8))
    save("validation_issues.filtered_duplicates", svc.issues(ADMIN, jid, code="DUPLICATE_ROW"))
    save("validation_quality_score.available", svc.quality_score(ADMIN, jid))
    save("validation_kpi_readiness.available", svc.kpi_readiness(ADMIN, jid))
    save("eda_overview.available", svc.eda_overview(ADMIN, "saas"))
    save("eda_distribution.numeric", svc.eda_distribution(ADMIN, "saas", "revenue_amount", 8))
    save("eda_distribution.category", svc.eda_distribution(ADMIN, "saas", "funding_stage"))
    save("eda_correlations.available", svc.eda_correlations(ADMIN, "saas"))
    save("eda_automated.available", svc.eda_automated(ADMIN, "saas"))
    save("eda_automated_status.done", svc.eda_automated_status(ADMIN, "saas"))
    save("analysis_summary.available_with_warnings", svc.analysis_summary(ADMIN, "saas", page_size=5))

    svc.start_validation(ADMIN, "short", OPTS)
    save("analysis_summary.insufficient_trend", svc.analysis_summary(ADMIN, "short", page_size=3))
    svc.start_validation(ADMIN, "idsonly", OPTS)
    save("analysis_summary.unavailable_no_numeric", svc.analysis_summary(ADMIN, "idsonly"))
    e = svc.start_validation(ADMIN, "empty", OPTS)
    save("validation_issues.empty_dataset", svc.issues(ADMIN, e.body["data"]["job_id"]))
    q = svc.results.create_run("t1", "saas", {})
    save("validation_issues.job_not_finished_409", svc.issues(ADMIN, q.job_id))
    save("error.forbidden_403", svc.start_validation(VIEWER, "saas", OPTS))
    save("error.not_found_404", svc.job_status(OTHER, jid))
    save("error.invalid_parameter_422", svc.eda_distribution(ADMIN, "saas", "no_such_column"))
    svc.start_validation(ADMIN, "nbfc", OPTS)
    save("nbfc_analysis_summary.available", svc.analysis_summary(ADMIN, "nbfc"))


if __name__ == "__main__":
    main()
