from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse


def build_router(service, auth_dependency) -> APIRouter:
    router = APIRouter(prefix="/eda", tags=["eda"])

    def out(resp):
        return JSONResponse(status_code=resp.http_status, content=resp.body)

    @router.get("/{dataset_id}/overview")
    def overview(dataset_id: str, auth=Depends(auth_dependency)):
        return out(service.eda_overview(auth, dataset_id))

    @router.get("/{dataset_id}/distribution")
    def distribution(dataset_id: str, column: Optional[str] = None, bins: Optional[int] = None,
                     auth=Depends(auth_dependency)):
        return out(service.eda_distribution(auth, dataset_id, column, bins))

    @router.get("/{dataset_id}/correlations")
    def correlations(dataset_id: str, auth=Depends(auth_dependency)):
        return out(service.eda_correlations(auth, dataset_id))

    @router.get("/{dataset_id}/automated")
    def automated(dataset_id: str, auth=Depends(auth_dependency)):
        return out(service.eda_automated(auth, dataset_id))

    @router.get("/{dataset_id}/automated/status")
    def automated_status(dataset_id: str, auth=Depends(auth_dependency)):
        return out(service.eda_automated_status(auth, dataset_id))

    return router
