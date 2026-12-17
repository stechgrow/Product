"""Local dataset snapshots, original uploads, and job state."""

import json
from collections.abc import Iterable
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import RLock
from typing import Any
from uuid import UUID

from app.core.config import STORAGE_DIR

snapshot_lock = RLock()


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as target:
        temporary = Path(target.name)
        try:
            json.dump(value, target, ensure_ascii=False, allow_nan=False)
            target.close()
            with snapshot_lock:
                temporary.replace(path)
        finally:
            target.close()
            temporary.unlink(missing_ok=True)


def read_json(path: Path) -> Any:
    try:
        with snapshot_lock:
            contents = path.read_text(encoding="utf-8")
        return json.loads(contents)
    except FileNotFoundError:
        return None


def identifier(value: str) -> str | None:
    try:
        return str(UUID(value))
    except ValueError:
        return None


def source_path(dataset_id: str) -> Path:
    return STORAGE_DIR / f"{dataset_id}.source"


def save(dataset_id: str, rows: list[dict[str, Any]], metadata: dict[str, Any],
         profile: dict[str, Any]) -> None:
    atomic_json(STORAGE_DIR / f"{dataset_id}.dataset.json", {
        "rows": rows, "metadata": metadata, "profile": profile,
    })


def get_dataset(dataset_id: str) -> dict[str, Any] | None:
    key = identifier(dataset_id)
    if key is None:
        return None
    snapshot = read_json(STORAGE_DIR / f"{key}.dataset.json")
    if snapshot is not None:
        return snapshot
    metadata = read_json(STORAGE_DIR / f"{key}.meta.json")
    rows = read_json(STORAGE_DIR / f"{key}.json")
    if metadata is None or rows is None:
        return None
    return {"rows": rows, "metadata": metadata, "profile": None}


def history() -> list[dict[str, Any]]:
    current = [read_json(path)["metadata"] for path in STORAGE_DIR.glob("*.dataset.json")]
    existing_ids = {item["dataset_id"] for item in current}
    for path in STORAGE_DIR.glob("*.meta.json"):
        metadata = read_json(path)
        if metadata["dataset_id"] not in existing_ids:
            current.append(metadata)
    return current


def save_job(job_id: str, job: dict[str, Any]) -> None:
    atomic_json(STORAGE_DIR / f"{job_id}.job.json", job)


def get_job(job_id: str) -> dict[str, Any] | None:
    key = identifier(job_id)
    return read_json(STORAGE_DIR / f"{key}.job.json") if key else None


def jobs() -> Iterable[dict[str, Any]]:
    for path in STORAGE_DIR.glob("*.job.json"):
        yield read_json(path)


def save_mapping_run(run_id: str, state: dict[str, Any]) -> None:
    atomic_json(STORAGE_DIR / "mapping" / f"{run_id}.json", state)


def get_mapping_run(run_id: str) -> dict[str, Any] | None:
    key = identifier(run_id)
    return read_json(STORAGE_DIR / "mapping" / f"{key}.json") if key else None
