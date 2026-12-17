from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Nonempty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
DataType = Literal["string", "integer", "number", "boolean", "date"]
MappingStatus = Literal[
    "auto_mapped", "needs_confirmation", "validation_warning", "approved", "unmapped", "rejected",
]
MatchMethod = Literal["exact", "alias", "semantic", "manual"]
ReviewAction = Literal["approve", "override", "skip", "reject"]


class CatalogAlias(BaseModel):
    name: Nonempty
    sub_sector_ids: list[Nonempty] = Field(default_factory=list)


class CatalogField(BaseModel):
    field_code: Nonempty
    display_name: Nonempty
    data_type: DataType
    unit: Nonempty | None = None
    currency: Nonempty | None = None
    aliases: list[CatalogAlias] = Field(default_factory=list)
    sub_sector_ids: list[Nonempty] = Field(default_factory=list)


class FieldCatalog(BaseModel):
    version: Nonempty
    sub_sector_ids: list[Nonempty] = Field(min_length=1)
    fields: list[CatalogField] = Field(min_length=1)

    @model_validator(mode="after")
    def check_references(self):
        sectors = set(self.sub_sector_ids)
        codes = [field.field_code for field in self.fields]
        if len(codes) != len(set(codes)):
            raise ValueError("Canonical field codes must be unique.")
        for field in self.fields:
            if set(field.sub_sector_ids) - sectors:
                raise ValueError(f"Unknown sub-sector on field {field.field_code}.")
            applicable_sectors = set(field.sub_sector_ids) or sectors
            for alias in field.aliases:
                if set(alias.sub_sector_ids) - applicable_sectors:
                    raise ValueError(f"Unknown or inapplicable sub-sector on alias for {field.field_code}.")
        return self


class MappingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sub_sector_id: Nonempty


class FieldOption(BaseModel):
    field_code: str
    display_name: str
    data_type: DataType
    unit: str | None
    currency: str | None


class MappingCandidate(BaseModel):
    field: FieldOption
    match_method: MatchMethod
    confidence: float | None = Field(ge=0, le=1)
    reason: str
    validation_issues: list[str]


class ColumnMapping(BaseModel):
    column_id: str
    source_header: str
    normalized_header: str
    inferred_type: str
    sample_values: list[Any]
    status: MappingStatus
    suggested_field: FieldOption | None = None
    selected_field: FieldOption | None = None
    match_method: MatchMethod | None = None
    confidence: float | None = None
    reason: str
    candidates: list[MappingCandidate] = Field(default_factory=list)
    validation_issues: list[str] = Field(default_factory=list)
    eligible_for_use: bool = False
    review_action: ReviewAction | None = None
    reviewed_at: datetime | None = None
    revision: int = 0


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: ReviewAction
    expected_revision: int = Field(ge=0)
    field_code: Nonempty | None = None
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None

    @model_validator(mode="after")
    def check_field_selection(self):
        if self.action == "override" and self.field_code is None:
            raise ValueError("field_code is required for an override.")
        if self.action in {"skip", "reject"} and self.field_code is not None:
            raise ValueError("field_code is only accepted for approve or override.")
        return self


class MappingRun(BaseModel):
    mapping_run_id: str
    dataset_id: str
    sub_sector_id: str
    catalog_version: str
    profile_refreshed_at: datetime
    created_at: datetime
    updated_at: datetime
    is_current: bool
    mapping_completion: float
    mapped_column_count: int
    total_column_count: int
    columns: list[ColumnMapping]


class ReviewEvent(BaseModel):
    column_id: str
    action: ReviewAction
    revision: int
    previous_field_code: str | None
    field_code: str | None
    status: MappingStatus
    note: str | None
    reviewed_at: datetime
