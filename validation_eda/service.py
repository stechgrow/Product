"""Service layer: every endpoint's behaviour, as plain functions returning (http_status, envelope).

The FastAPI routes are thin wrappers around these methods, so tenant isolation, role checks, error mapping and
all five screen states are testable without a web framework.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Dict, Optional

from .adapters.auth import AuthContext, Authorizer, Forbidden
from .adapters.repositories import (DatasetRepository, LibraryRepository, ResultRepository, RunRecord)
from .analytics import correlation, distribution, overview, summary
from .analytics.common import UnknownColumn
from .analytics.table import BadTableRequest
from .config.loader import ConfigRegistry
from .core.checks.base import EmptyDatasetError, RunOptions
from .core.engine import run_validation
from .core.envelope import envelope
from .jobs.tasks import InlineJobRunner, JobRunner

log = logging.getLogger("validation_eda.service")


@dataclass
class ServiceResponse:
    http_status: int
    body: Dict[str, Any]


def _err(http: int, status: str, code: str, reason: str, recs=None) -> ServiceResponse:
    return ServiceResponse(http, envelope(status, None, code, reason, {"generated_at": _now()}, [], recs or []))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ValidationEdaService:
    def __init__(self, datasets: DatasetRepository, results: ResultRepository, registry: ConfigRegistry,
                 library: Optional[LibraryRepository] = None, runner: Optional[JobRunner] = None,
                 authorizer: Optional[Authorizer] = None):
        self.datasets, self.results, self.registry = datasets, results, registry
        self.library = library
        self.runner = runner or InlineJobRunner()
        self.authz = authorizer or Authorizer()

    # ------------------------------------------------------------------ guards
    def _guard(self, auth: AuthContext, action: str) -> Optional[ServiceResponse]:
        try:
            self.authz.check(auth, action)
        except Forbidden:
            return _err(403, "error", "FORBIDDEN", "You do not have access to this action.")
        return None

    def _finished_run(self, auth: AuthContext, job_id: str):
        run = self.results.get_run(auth.tenant_id, job_id)
        if run is None:
            return None, _err(404, "error", "NOT_FOUND", "The requested item was not found.")
        if run.status in ("queued", "processing"):
            return None, _err(409, "unavailable", "JOB_NOT_FINISHED", f"The validation job is {run.status}. Try again shortly.")
        if run.status == "failed":
            status = "unavailable" if run.reason_code == "EMPTY_DATASET" else "error"
            return None, _err(409, status, run.reason_code or "JOB_FAILED", run.reason or "The validation job failed.")
        return run, None

    def _dataset_result(self, auth: AuthContext, dataset_id: str):
        ds = self.datasets.get(auth.tenant_id, dataset_id)
        if ds is None:
            return None, _err(404, "error", "NOT_FOUND", "The requested item was not found.")
        run = self.results.latest_done_for_dataset(auth.tenant_id, dataset_id)
        if run is None:
            return None, _err(409, "unavailable", "VALIDATION_REQUIRED",
                              "Validation has not been run for this dataset yet.",
                              [{"code": "RUN_VALIDATION", "message": "Run validation first, then reload.", "field": None,
                                "source": "engine"}])
        return run.result, None

    # ------------------------------------------------------------------ validation endpoints
    def start_validation(self, auth: AuthContext, dataset_id: str, options: Optional[Dict[str, Any]] = None) -> ServiceResponse:
        if (r := self._guard(auth, "validation:run")):
            return r
        ds = self.datasets.get(auth.tenant_id, dataset_id)
        if ds is None:
            return _err(404, "error", "NOT_FOUND", "The requested item was not found.")
        try:
            self.registry.get(ds.sub_sector_key)
        except KeyError:
            return _err(422, "error", "UNKNOWN_SUB_SECTOR", "No configuration exists for this sub-sector.")
        options = options or {}
        if options.get("as_of"):
            try:
                date.fromisoformat(options["as_of"])
            except ValueError:
                return _err(422, "error", "INVALID_PARAMETER", "as_of must be an ISO date (YYYY-MM-DD).")
        run = self.results.create_run(auth.tenant_id, dataset_id, options)
        self.runner.submit(self._execute, run.job_id, auth.tenant_id)
        run = self.results.get_run(auth.tenant_id, run.job_id)
        return ServiceResponse(202, envelope("available", {"job_id": run.job_id, "job_status": run.status},
                                             meta={"dataset_id": dataset_id, "generated_at": _now()}))

    def _execute(self, job_id: str, tenant_id: str) -> None:
        run = self.results.get_run(tenant_id, job_id)
        run.status = "processing"
        self.results.save(run)
        try:
            ds = self.datasets.get(tenant_id, run.dataset_id)
            cfg = self.registry.get(ds.sub_sector_key)
            o = run.options
            opts = RunOptions(as_of=date.fromisoformat(o["as_of"]) if o.get("as_of") else date.today(),
                              declared_currency=o.get("declared_currency") or ds.declared_currency,
                              declared_units=o.get("declared_units") or {})
            run.result = run_validation(ds.raw, ds.mapping, cfg, opts, self.library)
            run.status = "done"
        except EmptyDatasetError:
            run.status, run.reason_code, run.reason = "failed", "EMPTY_DATASET", "The uploaded file has no data rows."
        except Exception:                                    # noqa: BLE001 - never leak internals to the caller
            log.exception("validation job %s failed", job_id)
            run.status, run.reason_code, run.reason = "failed", "JOB_FAILED", "The validation could not be completed."
        run.finished_at = _now()
        self.results.save(run)

    def job_status(self, auth: AuthContext, job_id: str) -> ServiceResponse:
        if (r := self._guard(auth, "validation:read")):
            return r
        run = self.results.get_run(auth.tenant_id, job_id)
        if run is None:
            return _err(404, "error", "NOT_FOUND", "The requested item was not found.")
        return ServiceResponse(200, envelope("available", {"job_id": run.job_id, "job_status": run.status,
                                                           "reason_code": run.reason_code, "reason": run.reason,
                                                           "created_at": run.created_at, "finished_at": run.finished_at},
                                             meta={"dataset_id": run.dataset_id, "generated_at": _now()}))

    def issues(self, auth: AuthContext, job_id: str, page: int = 1, page_size: int = 50,
               severity: Optional[str] = None, code: Optional[str] = None, field: Optional[str] = None) -> ServiceResponse:
        if (r := self._guard(auth, "validation:read")):
            return r
        if page < 1 or not 1 <= page_size <= 200 or (severity and severity not in ("error", "warning", "info")):
            return _err(422, "error", "INVALID_PARAMETER", "page >= 1, page_size 1-200, severity error|warning|info.")
        run, bad = self._finished_run(auth, job_id)
        if bad:
            return bad
        res = run.result
        items = [i for i in res.issues if (not severity or i.severity == severity) and (not code or i.issue_code == code)
                 and (not field or i.field == field)]
        total = len(items)
        chunk = items[(page - 1) * page_size: page * page_size]
        data = {"issues": [i.to_dict() for i in chunk], "counts": res.issue_counts(),
                "pagination": {"page": page, "page_size": page_size, "total_issues": total,
                               "total_pages": max(1, -(-total // page_size))}}
        return ServiceResponse(200, envelope("available", data, meta=self._vmeta(run, res)))

    def quality_score(self, auth: AuthContext, job_id: str) -> ServiceResponse:
        if (r := self._guard(auth, "validation:read")):
            return r
        run, bad = self._finished_run(auth, job_id)
        if bad:
            return bad
        q = run.result.quality
        if q.get("overall_score") is None:
            return _err(200, "unavailable", "SCORE_NOT_CALCULABLE", q.get("explanation", "No score could be calculated."))
        return ServiceResponse(200, envelope("available", q, meta=self._vmeta(run, run.result), recommendations=run.result.recommendations))

    def kpi_readiness(self, auth: AuthContext, job_id: str) -> ServiceResponse:
        if (r := self._guard(auth, "validation:read")):
            return r
        run, bad = self._finished_run(auth, job_id)
        if bad:
            return bad
        res = run.result
        if res.readiness is None:
            return _err(200, "unavailable", "LIBRARY_NOT_AVAILABLE", "The field library is not available, so KPI readiness cannot be checked.")
        if not res.readiness:
            return _err(200, "unavailable", "KPI_DEFINITIONS_NOT_FOUND", "No KPI definitions were found for this sub-sector in the library.")
        return ServiceResponse(200, envelope("available", {"kpis": res.readiness}, meta=self._vmeta(run, res),
                                             recommendations=res.recommendations))

    @staticmethod
    def _vmeta(run: RunRecord, res) -> Dict[str, Any]:
        return {"job_id": run.job_id, "dataset_id": run.dataset_id, "sub_sector": res.cfg.name, "generated_at": _now()}

    # ------------------------------------------------------------------ EDA and analysis endpoints
    def _with_result(self, auth: AuthContext, action: str, dataset_id: str, build):
        if (r := self._guard(auth, action)):
            return r
        res, bad = self._dataset_result(auth, dataset_id)
        if bad:
            return bad
        try:
            return build(res)
        except (UnknownColumn, BadTableRequest) as e:
            return _err(422, "error", "INVALID_PARAMETER", f"Invalid request: {e}")
        except ValueError as e:
            return _err(422, "error", "INVALID_PARAMETER", str(e))

    def eda_overview(self, auth, dataset_id):
        return self._with_result(auth, "eda:read", dataset_id, lambda res: ServiceResponse(
            200, envelope("available", overview.build_overview(res), meta=summary.meta(res), recommendations=res.recommendations)))

    def eda_distribution(self, auth, dataset_id, column: Optional[str], bins: Optional[int] = None):
        def build(res):
            c = distribution.build_distribution(res, column, bins)
            return ServiceResponse(200, envelope(c["status"], c if c["status"] == "available" else None,
                                                 c.get("reason_code"), c.get("reason"), summary.meta(res, [column])))
        return self._with_result(auth, "eda:read", dataset_id, build)

    def eda_correlations(self, auth, dataset_id):
        def build(res):
            c = correlation.build_correlations(res)
            return ServiceResponse(200, envelope(c["status"], c if c["status"] == "available" else None,
                                                 c.get("reason_code"), c.get("reason"), summary.meta(res)))
        return self._with_result(auth, "eda:read", dataset_id, build)

    def eda_automated(self, auth, dataset_id):
        return self._with_result(auth, "eda:read", dataset_id, lambda res: ServiceResponse(200, summary.automated_eda(res)))

    def eda_automated_status(self, auth, dataset_id):
        if (r := self._guard(auth, "eda:read")):
            return r
        if self.datasets.get(auth.tenant_id, dataset_id) is None:
            return _err(404, "error", "NOT_FOUND", "The requested item was not found.")
        run = self.results.latest_done_for_dataset(auth.tenant_id, dataset_id)
        st = "done" if run else "not_started"
        return ServiceResponse(200, envelope("available", {"job_status": st}, meta={"dataset_id": dataset_id, "generated_at": _now()}))

    def analysis_summary(self, auth, dataset_id, page: int = 1, page_size: int = 20, sort_key: Optional[str] = None,
                         direction: str = "desc"):
        return self._with_result(auth, "analysis:read", dataset_id, lambda res: ServiceResponse(
            200, summary.analysis_summary(res, page, page_size, sort_key, direction)))
