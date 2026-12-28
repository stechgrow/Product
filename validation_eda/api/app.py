"""Mounts the three routers. Tested with FastAPI TestClient and run on a local dev server. In the real app,
`auth_dependency` is the shared tenant/role dependency and the repositories are the database-backed implementations.
Host apps that use `mount()` instead of `create_app()` must also call `register_handlers(app)` so FastAPI
RequestValidationError responses use the standard envelope. Paths here are drafts pending the API contract."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from ..core.envelope import envelope
from . import routes_analysis, routes_eda, routes_validation


def _validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    parts = []
    for err in exc.errors():
        loc = ".".join(str(p) for p in err.get("loc", ()) if p not in ("query", "body", "path"))
        msg = err.get("msg", "invalid value")
        parts.append(f"{loc}: {msg}" if loc else msg)
    reason = "Invalid request: " + "; ".join(parts) if parts else "Invalid request parameters."
    body = envelope("error", None, "INVALID_PARAMETER", reason,
                    {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    return JSONResponse(status_code=422, content=body)


def register_handlers(app: FastAPI) -> None:
    """Register module exception handlers on a FastAPI app.

    Called automatically by `create_app()`. Host apps that call `mount()` directly must call this too.
    """
    app.add_exception_handler(RequestValidationError, _validation_error_handler)


def mount(service, auth_dependency, prefix: str = "") -> APIRouter:
    router = APIRouter(prefix=prefix)
    router.include_router(routes_validation.build_router(service, auth_dependency))
    router.include_router(routes_eda.build_router(service, auth_dependency))
    router.include_router(routes_analysis.build_router(service, auth_dependency))
    return router


def create_app(service, auth_dependency, prefix: str = "") -> FastAPI:
    app = FastAPI(title="StechGrow Validation, Analytics and EDA")
    register_handlers(app)
    app.include_router(mount(service, auth_dependency, prefix))
    return app
