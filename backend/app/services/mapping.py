"""Create, read, and review persisted column mappings."""

import logging
from os import getenv
from pathlib import Path
from typing import Any
from uuid import UUID, uuid5

from app.repositories import datasets
from app.schemas.dataset import ProfileColumn
from app.schemas.mapping import CatalogField, FieldCatalog, FieldOption, MappingRun, ReviewRequest
from app.services.ingestion import fail
from app.services.matching import SemanticMatcher, field_option, propose_mappings, validation_issues
from app.services.uploads import dataset_profile, now, require_dataset

logger = logging.getLogger(__name__)


def load_catalog() -> FieldCatalog:
    path = getenv("STECHGROW_FIELD_CATALOG")
    if not path:
        fail("The Standard Field Library catalog is not configured.", 503, code="catalog_unavailable")
    try:
        return FieldCatalog.model_validate_json(Path(path).read_bytes())
    except (OSError, ValueError):
        logger.warning("Unable to load the configured field catalog.")
        fail("The Standard Field Library catalog could not be loaded.", 503, code="catalog_unavailable")


def applicable_fields(catalog: FieldCatalog, sub_sector_id: str) -> list[CatalogField]:
    if sub_sector_id not in catalog.sub_sector_ids:
        fail("The selected sub-sector is not in the Standard Field Library.", code="unknown_sub_sector")
    return [field for field in catalog.fields
            if not field.sub_sector_ids or sub_sector_id in field.sub_sector_ids]


def profile_revision(snapshot: dict[str, Any]) -> str:
    profile = snapshot["profile"]
    return profile["last_refreshed_at"] if profile is not None else snapshot["metadata"]["uploaded_at"]


def require_run(run_id: str) -> dict[str, Any]:
    state = datasets.get_mapping_run(run_id)
    if state is None:
        fail("Mapping run not found.", 404, code="mapping_run_not_found")
    return state


def mapping_run_id(snapshot: dict[str, Any], sub_sector_id: str) -> str:
    dataset_id = UUID(snapshot["metadata"]["dataset_id"])
    return str(uuid5(dataset_id, f"{profile_revision(snapshot)}:{sub_sector_id}"))


def to_response(state: dict[str, Any], *, is_current: bool) -> MappingRun:
    columns = state["columns"]
    if not is_current:
        columns = [{**column, "eligible_for_use": False} for column in columns]
    count = sum(column["eligible_for_use"] for column in columns)
    return MappingRun.model_validate({
        **state,
        "columns": columns,
        "is_current": is_current,
        "mapped_column_count": count,
        "total_column_count": len(columns),
        "mapping_completion": round(100 * count / len(columns), 2) if columns else 0.0,
    })


def start_mapping(
    dataset_id: str, sub_sector_id: str, matcher: SemanticMatcher | None,
) -> tuple[MappingRun, bool]:
    with datasets.snapshot_lock:
        snapshot = require_dataset(dataset_id)
        dataset_id = snapshot["metadata"]["dataset_id"]
        revision = profile_revision(snapshot)
        run_id = mapping_run_id(snapshot, sub_sector_id)
        existing = datasets.get_mapping_run(run_id)
        if existing is not None:
            return to_response(existing, is_current=True), False

    catalog = load_catalog()
    fields = applicable_fields(catalog, sub_sector_id)
    profile = dataset_profile(snapshot)
    columns = [ProfileColumn.model_validate(column) for column in profile["columns"]]
    suggestions = propose_mappings(run_id, columns, fields, sub_sector_id, matcher)
    timestamp = now()
    state = {
        "mapping_run_id": run_id, "dataset_id": dataset_id, "sub_sector_id": sub_sector_id,
        "catalog_version": catalog.version, "profile_refreshed_at": revision,
        "created_at": timestamp, "updated_at": timestamp,
        "columns": [column.model_dump(mode="json") for column in suggestions],
        "fields": {field.field_code: field_option(field).model_dump(mode="json") for field in fields},
        "decisions": [],
    }
    with datasets.snapshot_lock:
        if profile_revision(require_dataset(dataset_id)) != revision:
            fail("The dataset profile changed. Start a mapping run for the updated profile.",
                 409, code="stale_mapping_run")
        existing = datasets.get_mapping_run(run_id)
        if existing is not None:
            return to_response(existing, is_current=True), False
        datasets.save_mapping_run(run_id, state)
    return to_response(state, is_current=True), True


def read_mapping(run_id: str) -> MappingRun:
    state = require_run(run_id)
    snapshot = require_dataset(state["dataset_id"])
    return to_response(state, is_current=state["profile_refreshed_at"] == profile_revision(snapshot))


def read_current_mapping(dataset_id: str, sub_sector_id: str) -> MappingRun:
    with datasets.snapshot_lock:
        snapshot = require_dataset(dataset_id)
        state = require_run(mapping_run_id(snapshot, sub_sector_id.strip()))
        return to_response(state, is_current=True)


def resolve_field(column: dict[str, Any], state: dict[str, Any], review: ReviewRequest) -> FieldOption:
    code = review.field_code
    if review.action == "approve":
        candidates = column["candidates"]
        if code is None and len(candidates) > 1:
            fail("Choose a field_code when several suggestions are available.", code="ambiguous_mapping")
        if code is None:
            suggested = column["selected_field"] or column["suggested_field"]
            code = suggested["field_code"] if suggested else None
        allowed = {item["field"]["field_code"] for item in candidates}
        if column["selected_field"]:
            allowed.add(column["selected_field"]["field_code"])
        if code not in allowed:
            fail("Approve a suggested field or use override to choose a different field.",
                 code="invalid_suggestion")
    option = state["fields"].get(code)
    if option is None:
        fail("The selected field is not available in this mapping run.", code="unknown_field")
    return FieldOption.model_validate(option)


def apply_review(
    column: dict[str, Any], state: dict[str, Any], source: ProfileColumn, review: ReviewRequest,
) -> None:
    action = review.action
    if action in {"skip", "reject"}:
        column.update({
            "status": "unmapped" if action == "skip" else "rejected",
            "selected_field": None, "eligible_for_use": False, "validation_issues": [],
            "reason": "The reviewer skipped this source column." if action == "skip"
            else "The reviewer rejected the mapping.",
        })
        return

    selected = resolve_field(column, state, review)
    for other in state["columns"]:
        target = other["selected_field"]
        if other["column_id"] != column["column_id"] and target and target["field_code"] == selected.field_code:
            fail("That canonical field is already assigned to another source column.",
                 409, code="field_already_mapped")

    issues = validation_issues(source, selected)
    matched = next((item for item in column["candidates"]
                    if item["field"]["field_code"] == selected.field_code), None)
    manual = action == "override" or matched is None
    column.update({
        "status": "validation_warning" if issues else "approved",
        "selected_field": selected.model_dump(mode="json"), "eligible_for_use": not issues,
        "validation_issues": issues, "match_method": "manual" if manual else matched["match_method"],
        "confidence": None if manual else matched["confidence"],
        "reason": "The reviewer chose a canonical field." if action == "override"
        else "The reviewer approved the selected field.",
    })


def review_mapping(run_id: str, column_id: str, review: ReviewRequest) -> MappingRun:
    with datasets.snapshot_lock:
        state = require_run(run_id)
        snapshot = require_dataset(state["dataset_id"])
        if state["profile_refreshed_at"] != profile_revision(snapshot):
            fail("The dataset profile changed. Start a new mapping run before reviewing columns.",
                 409, code="stale_mapping_run")
        index = next((i for i, item in enumerate(state["columns"]) if item["column_id"] == column_id), None)
        if index is None:
            fail("Source column not found in this mapping run.", 404, code="mapping_column_not_found")
        column = state["columns"][index]
        if column["revision"] != review.expected_revision:
            fail("This column already changed. Reload the mapping run before submitting another review.",
                 409, code="mapping_revision_conflict")

        previous = column["selected_field"]
        source = ProfileColumn.model_validate(dataset_profile(snapshot)["columns"][index])
        apply_review(column, state, source, review)
        timestamp = now()
        column.update(revision=column["revision"] + 1, review_action=review.action, reviewed_at=timestamp)
        selected = column["selected_field"]
        state["decisions"].append({
            "column_id": column_id, "action": review.action, "revision": column["revision"],
            "previous_field_code": previous["field_code"] if previous else None,
            "field_code": selected["field_code"] if selected else None, "status": column["status"],
            "note": review.note, "reviewed_at": timestamp,
        })
        state["updated_at"] = timestamp
        datasets.save_mapping_run(state["mapping_run_id"], state)
    return to_response(state, is_current=True)
