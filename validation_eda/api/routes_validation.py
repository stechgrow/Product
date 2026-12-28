from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from .schemas import RunValidationRequest


def build_router(service, auth_dependency) -> APIRouter:
    router = APIRouter(prefix="/validation", tags=["validation"])

    def out(resp):
        return JSONResponse(status_code=resp.http_status, content=resp.body)

    @router.post("/jobs/{dataset_id}/run", status_code=202)
    def run(dataset_id: str, body: Optional[RunValidationRequest] = None, auth=Depends(auth_dependency)):
        return out(service.start_validation(auth, dataset_id, body.model_dump() if body else {}))

    @router.get("/jobs/{job_id}/status")
    def status(job_id: str, auth=Depends(auth_dependency)):
        return out(service.job_status(auth, job_id))

    @router.get("/jobs/{job_id}/issues")
    def issues(job_id: str, page: int = 1, page_size: int = 50, severity: Optional[str] = None,
               code: Optional[str] = None, field: Optional[str] = None, auth=Depends(auth_dependency)):
        return out(service.issues(auth, job_id, page, page_size, severity, code, field))

    @router.get("/jobs/{job_id}/quality-score")
    def quality(job_id: str, auth=Depends(auth_dependency)):
        return out(service.quality_score(auth, job_id))

    @router.get("/jobs/{job_id}/kpi-readiness")
    def readiness(job_id: str, auth=Depends(auth_dependency)):
        return out(service.kpi_readiness(auth, job_id))

    return router
