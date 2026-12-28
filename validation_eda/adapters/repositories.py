"""Interfaces to data owned by other modules, plus in-memory/file implementations for dev and tests.

The database owner defines the real tables. This module never creates tables or migrations.
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Protocol, Set

import pandas as pd

from .mapping_input import MappingInput


# --------------------------------------------------------------------------- library (read only)
class LibraryRepository(Protocol):
    def get_kpis(self, library_sub_sector: str) -> List[Dict[str, Any]]: ...
    def known_fields(self, library_sub_sector: str) -> Set[str]: ...
    def sub_sector_exists(self, library_sub_sector: str) -> bool: ...


class WorkbookLibraryRepository:
    """Reads Stechgrow_Standard_Field_Library_v1.xlsx directly (stand-in until the seeded DB tables exist)."""

    def __init__(self, path: str):
        with pd.ExcelFile(path) as x:
            self._fields = x.parse("Standard Fields")
            self._kpis = x.parse("KPI Registry")
            self._catalogue = x.parse("Industry Catalogue")

    def sub_sector_exists(self, library_sub_sector: str) -> bool:
        return library_sub_sector in set(self._catalogue["Sub-sector"])

    def get_kpis(self, library_sub_sector: str) -> List[Dict[str, Any]]:
        rows = self._kpis[self._kpis["Sub-sector"] == library_sub_sector]
        out = []
        for _, r in rows.iterrows():
            req = [f.strip() for f in str(r["Required Fields"]).split(",") if f.strip() and f.strip().lower() != "nan"]
            opt = [f.strip() for f in str(r["Optional Fields"]).split(",") if f.strip() and f.strip().lower() != "nan"]
            out.append({"kpi": r["KPI"], "required_fields": req, "optional_fields": opt})
        return out

    def known_fields(self, library_sub_sector: str) -> Set[str]:
        f = self._fields
        scoped = f[(f["Scope"] == "Common") | (f["Sub-sector"] == library_sub_sector)]
        # KPI dependency rows are helper fields (e.g. acquisition_spend). They are known to the library.
        helpers = f[f["Scope"] == "KPI dependency"]
        return set(scoped["Canonical Field"]) | set(helpers["Canonical Field"])


# --------------------------------------------------------------------------- datasets and results
@dataclass
class DatasetRecord:
    dataset_id: str
    tenant_id: str
    sub_sector_key: str
    raw: pd.DataFrame                  # raw upload values as strings; never modified
    mapping: MappingInput
    name: str = ""
    declared_currency: Optional[str] = None


class DatasetRepository(Protocol):
    def get(self, tenant_id: str, dataset_id: str) -> Optional[DatasetRecord]: ...


class InMemoryDatasetRepository:
    def __init__(self):
        self._items: Dict[tuple, DatasetRecord] = {}

    def add(self, rec: DatasetRecord) -> None:
        self._items[(rec.tenant_id, rec.dataset_id)] = rec

    def get(self, tenant_id: str, dataset_id: str) -> Optional[DatasetRecord]:
        return self._items.get((tenant_id, dataset_id))     # another tenant's data is simply not found


@dataclass
class RunRecord:
    job_id: str
    tenant_id: str
    dataset_id: str
    status: str = "queued"             # queued | processing | done | failed
    reason: Optional[str] = None
    reason_code: Optional[str] = None
    created_at: str = ""
    finished_at: Optional[str] = None
    result: Any = None                 # ValidationResult
    options: Dict[str, Any] = field(default_factory=dict)


class ResultRepository(Protocol):
    def create_run(self, tenant_id: str, dataset_id: str, options: Dict[str, Any]) -> RunRecord: ...
    def get_run(self, tenant_id: str, job_id: str) -> Optional[RunRecord]: ...
    def latest_done_for_dataset(self, tenant_id: str, dataset_id: str) -> Optional[RunRecord]: ...
    def save(self, run: RunRecord) -> None: ...


class InMemoryResultRepository:
    def __init__(self):
        self._runs: Dict[str, RunRecord] = {}
        self._lock = threading.Lock()

    def create_run(self, tenant_id, dataset_id, options):
        run = RunRecord(uuid.uuid4().hex[:12], tenant_id, dataset_id, "queued", None, None,
                        datetime.now(timezone.utc).isoformat(timespec="seconds"), options=options)
        with self._lock:
            self._runs[run.job_id] = run
        return run

    def get_run(self, tenant_id, job_id):
        run = self._runs.get(job_id)
        return run if run and run.tenant_id == tenant_id else None

    def latest_done_for_dataset(self, tenant_id, dataset_id):
        done = [r for r in self._runs.values()
                if r.tenant_id == tenant_id and r.dataset_id == dataset_id and r.status == "done"]
        return sorted(done, key=lambda r: r.finished_at or "")[-1] if done else None

    def save(self, run: RunRecord) -> None:
        with self._lock:
            self._runs[run.job_id] = run
