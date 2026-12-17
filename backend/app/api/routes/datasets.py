from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, File, Form, Response, UploadFile, status

from app.repositories import datasets
from app.schemas.dataset import DatasetProfile, ErrorResponse, ProfileSelection, UploadJob, UploadResult
from app.services.ingestion import fail
from app.services.uploads import accept_file, dataset_profile, process_upload, queue_upload, require_dataset, run_job

router = APIRouter(
    prefix="/api/datasets",
    tags=["datasets"],
    responses={code: {"model": ErrorResponse} for code in (400, 404, 409, 413, 415, 422, 500, 501)},
)

SheetIndex = Annotated[int | None, Form(ge=0)]
HeaderRow = Annotated[int | None, Form(ge=1)]


@router.post("", response_model=UploadResult, status_code=status.HTTP_201_CREATED)
def upload_dataset(
    file: UploadFile = File(...), sheet_index: SheetIndex = None, header_row_number: HeaderRow = None,
) -> dict[str, Any]:
    selection = ProfileSelection(sheet_index=sheet_index, header_row_number=header_row_number)
    metadata = accept_file(file)
    try:
        result, _ = process_upload(metadata, selection)
    except Exception:
        datasets.source_path(metadata["dataset_id"]).unlink(missing_ok=True)
        raise
    return result


@router.post("/jobs", response_model=UploadJob, status_code=status.HTTP_202_ACCEPTED)
def create_upload_job(
    response: Response, background_tasks: BackgroundTasks,
    file: UploadFile = File(...), sheet_index: SheetIndex = None, header_row_number: HeaderRow = None,
) -> dict[str, Any]:
    selection = ProfileSelection(sheet_index=sheet_index, header_row_number=header_row_number)
    metadata = accept_file(file)
    dataset_id = metadata["dataset_id"]
    try:
        job = queue_upload(dataset_id)
    except Exception:
        datasets.source_path(dataset_id).unlink(missing_ok=True)
        raise
    response.headers["Location"] = f"/api/datasets/jobs/{dataset_id}"
    background_tasks.add_task(run_job, job.copy(), metadata, selection)
    return job


@router.get("/jobs/{job_id}", response_model=UploadJob)
def get_upload_job(job_id: str, response: Response) -> dict[str, Any]:
    job = datasets.get_job(job_id)
    if job is None:
        fail("Upload job not found.", 404, code="job_not_found")
    response.headers["Cache-Control"] = "no-store"
    return job


@router.get("")
def upload_history() -> list[dict[str, Any]]:
    return datasets.history()


@router.get("/{dataset_id}/profile", response_model=DatasetProfile)
def get_profile(dataset_id: str) -> dict[str, Any]:
    return dataset_profile(require_dataset(dataset_id))


@router.patch("/{dataset_id}/profile", response_model=DatasetProfile)
def select_sheet_or_header(dataset_id: str, selection: ProfileSelection) -> dict[str, Any]:
    snapshot = require_dataset(dataset_id)
    metadata = snapshot["metadata"]
    if not datasets.source_path(metadata["dataset_id"]).is_file():
        fail("The original file is unavailable. Upload it again to change the selection.",
             409, code="original_unavailable")
    current = snapshot["profile"]
    if "sheet_index" not in selection.model_fields_set and current:
        selection.sheet_index = current["selected_sheet_index"]
        if "header_row_number" not in selection.model_fields_set:
            selection.header_row_number = current["header_row_number"]
    _, profile = process_upload(metadata, selection)
    return profile


@router.get("/{dataset_id}")
def get_dataset(dataset_id: str) -> dict[str, Any]:
    snapshot = require_dataset(dataset_id)
    return {"dataset_id": snapshot["metadata"]["dataset_id"], "rows": snapshot["rows"]}
