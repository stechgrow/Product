from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ColumnInfo(BaseModel):
    name: str
    inferred_type: str
    null_count: int


class UploadResult(BaseModel):
    dataset_id: str
    status: Literal["ready"]
    original_filename: str
    format: Literal["csv", "xls", "xlsx", "json"]
    size_bytes: int
    row_count: int
    columns: list[ColumnInfo]
    warnings: list[str]
    uploaded_at: datetime


class ProfileColumn(ColumnInfo):
    normalized_name: str
    null_percentage: float
    distinct_count: int
    sample_values: list[Any]
    min: int | float | None
    max: int | float | None
    date_min: str | None
    date_max: str | None
    unit: str | None
    currency: str | None


class SheetInfo(BaseModel):
    index: int
    name: str


class DatasetProfile(BaseModel):
    dataset_id: str
    row_count: int
    columns: list[ProfileColumn]
    warnings: list[str]
    sheets: list[SheetInfo]
    selected_sheet_index: int | None
    header_row_number: int | None
    last_refreshed_at: datetime


class ProfileSelection(BaseModel):
    sheet_index: int | None = Field(default=None, ge=0)
    header_row_number: int | None = Field(default=None, ge=1)


class ErrorIssue(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    issues: list[ErrorIssue] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    detail: ErrorDetail


class UploadJob(BaseModel):
    job_id: str
    status: Literal["queued", "processing", "done", "failed"]
    stage: Literal["queued", "parsing", "profiling", "saving", "done", "failed"]
    progress_percent: int = Field(ge=0, le=100)
    updated_at: datetime
    result: UploadResult | None = None
    error: ErrorDetail | None = None
