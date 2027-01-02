"""Upload ingestion and local background-job lifecycle."""

import logging
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, UploadFile

from app.core.config import MAX_FILE_SIZE
from app.repositories import datasets
from app.schemas.dataset import ProfileSelection
from app.services.ingestion import ParsedDataset, fail, parse_dataset, validate_extension
from app.services.profiling import build_profile, summarize_columns

logger = logging.getLogger(__name__)

STAGE_PROGRESS = {"queued": 0, "parsing": 15, "profiling": 60, "saving": 90, "done": 100}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def require_dataset(dataset_id: str) -> dict[str, Any]:
    snapshot = datasets.get_dataset(dataset_id)
    if snapshot is None:
        fail("Dataset not found.", 404, code="dataset_not_found")
    return snapshot


def dataset_profile(snapshot: dict[str, Any]) -> dict[str, Any]:
    if snapshot["profile"] is not None:
        return snapshot["profile"]
    # Legacy uploads stored normalized rows and metadata only.
    metadata = snapshot["metadata"]
    names = [column["name"] for column in metadata["columns"]]
    parsed = ParsedDataset(names, snapshot["rows"])
    return build_profile(metadata["dataset_id"], parsed, metadata["uploaded_at"])


def validate_file_size(size: int) -> None:
    if size > MAX_FILE_SIZE:
        fail(f"The file exceeds the upload limit of {MAX_FILE_SIZE:,} bytes.", 413)


def accept_file(file: UploadFile) -> dict[str, Any]:
    filename = (file.filename or "").replace("\\", "/").rsplit("/", maxsplit=1)[-1]
    extension = Path(filename).suffix.lower()
    validate_extension(extension)
    if file.size is not None:
        validate_file_size(file.size)
    dataset_id = str(uuid4())
    original = datasets.source_path(dataset_id)
    original.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    with NamedTemporaryFile(dir=original.parent, delete=False) as target:
        temporary = Path(target.name)
        try:
            while chunk := file.file.read(1024 * 1024):
                size += len(chunk)
                validate_file_size(size)
                target.write(chunk)
            if not size:
                fail("The uploaded file is empty.", code="empty_file")
            target.close()
            temporary.replace(original)
        finally:
            target.close()
            temporary.unlink(missing_ok=True)
    return {
        "dataset_id": dataset_id,
        "status": "ready",
        "original_filename": filename,
        "format": extension[1:],
        "size_bytes": size,
        "uploaded_at": now(),
    }


def process_upload(
    metadata: dict[str, Any], selection: ProfileSelection,
    report: Callable[[str], None] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    dataset_id = metadata["dataset_id"]
    if report:
        report("parsing")
    parsed = parse_dataset(
        datasets.source_path(dataset_id), "." + metadata["format"],
        selection.sheet_index, selection.header_row_number,
    )
    if report:
        report("profiling")
    profile = build_profile(dataset_id, parsed, now())
    result = {
        **metadata,
        "row_count": profile["row_count"],
        "columns": summarize_columns(profile["columns"]),
        "warnings": profile["warnings"],
    }
    if report:
        report("saving")
    datasets.save(dataset_id, parsed.rows, result, profile)
    return result, profile


def update_job(job: dict[str, Any], stage: str, *, result=None, error=None) -> None:
    job.update({
        "stage": stage,
        "status": stage if stage in {"queued", "done", "failed"} else "processing",
        "progress_percent": STAGE_PROGRESS.get(stage, job["progress_percent"]),
        "updated_at": now(),
        "result": result,
        "error": error,
    })
    datasets.save_job(job["job_id"], job)


def queue_upload(dataset_id: str) -> dict[str, Any]:
    job = {"job_id": dataset_id, "progress_percent": 0}
    update_job(job, "queued")
    return job


def run_job(job: dict[str, Any], metadata: dict[str, Any], selection: ProfileSelection) -> None:
    try:
        result, _ = process_upload(metadata, selection, lambda stage: update_job(job, stage))
    except HTTPException as error:
        datasets.source_path(job["job_id"]).unlink(missing_ok=True)
        update_job(job, "failed", error=error.detail)
    except Exception:
        logger.exception("Upload processing failed for job %s", job["job_id"])
        datasets.source_path(job["job_id"]).unlink(missing_ok=True)
        update_job(job, "failed", error={
            "code": "internal_error", "message": "The server could not process the upload.",
        })
    else:
        update_job(job, "done", result=result)


def recover_interrupted_jobs() -> None:
    for job in datasets.jobs():
        if job["status"] not in {"queued", "processing"}:
            continue
        dataset_id = job["job_id"]
        snapshot = datasets.get_dataset(dataset_id)
        if snapshot:
            update_job(job, "done", result=snapshot["metadata"])
        else:
            datasets.source_path(dataset_id).unlink(missing_ok=True)
            update_job(job, "failed", error={
                "code": "processing_interrupted",
                "message": "Upload processing was interrupted. Please upload the file again.",
            })
