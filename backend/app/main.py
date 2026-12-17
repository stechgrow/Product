from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.api.routes.datasets import router as datasets_router
from app.api.routes.mapping import router as mapping_router
from app.schemas.dataset import ErrorDetail, ErrorResponse
from app.services.ingestion import ERROR_CODES
from app.services.uploads import recover_interrupted_jobs


@asynccontextmanager
async def lifespan(app: FastAPI):
    recover_interrupted_jobs()
    yield


app = FastAPI(title="Stechgrow dataset API", version="0.3.0", lifespan=lifespan)
app.include_router(datasets_router)
app.include_router(mapping_router)


def error_response(status_code: int, detail: ErrorDetail, headers=None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(detail=detail).model_dump(mode="json"),
        headers=headers,
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, error: HTTPException) -> JSONResponse:
    if isinstance(error.detail, dict):
        detail = ErrorDetail.model_validate(error.detail)
    else:
        detail = ErrorDetail(code=ERROR_CODES.get(error.status_code, "request_failed"),
                             message=str(error.detail))
    return error_response(error.status_code, detail, error.headers)


@app.exception_handler(RequestValidationError)
async def request_error(request: Request, error: RequestValidationError) -> JSONResponse:
    issues = [{key: issue[key] for key in ("loc", "msg", "type")} for issue in error.errors()]
    return error_response(422, ErrorDetail(
        code="invalid_request", message=issues[0]["msg"], issues=issues,
    ))


@app.exception_handler(Exception)
async def unexpected_error(request: Request, error: Exception) -> JSONResponse:
    return error_response(500, ErrorDetail(
        code="internal_error", message="An unexpected server error occurred.",
    ))


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
