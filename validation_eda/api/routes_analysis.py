from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse


def build_router(service, auth_dependency) -> APIRouter:
    router = APIRouter(prefix="/analysis", tags=["analysis"])

    @router.get("/{dataset_id}/summary")
    def summary(dataset_id: str, page: int = 1, page_size: int = 20, sort_key: Optional[str] = None,
                direction: str = "desc", auth=Depends(auth_dependency)):
        resp = service.analysis_summary(auth, dataset_id, page, page_size, sort_key, direction)
        return JSONResponse(status_code=resp.http_status, content=resp.body)

    return router
