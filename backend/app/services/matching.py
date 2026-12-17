"""Suggest canonical fields using exact names, approved aliases, and optional semantic candidates."""

import logging
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from typing import NamedTuple
from uuid import UUID, uuid5

from app.schemas.dataset import ProfileColumn
from app.schemas.mapping import CatalogField, ColumnMapping, FieldOption, MappingCandidate, MatchMethod
from app.services.profiling import normalized_header

logger = logging.getLogger(__name__)


class SemanticCandidate(NamedTuple):
    field_code: str
    confidence: float
    reason: str


SemanticMatcher = Callable[[ProfileColumn, str, Sequence[FieldOption]], Sequence[SemanticCandidate]]


def field_option(field: CatalogField) -> FieldOption:
    return FieldOption.model_validate(field.model_dump())


def validation_issues(column: ProfileColumn, field: FieldOption) -> list[str]:
    issues = []
    if not column.sample_values:
        issues.append("No non-null values are available to verify the field type.")
    elif column.inferred_type != field.data_type and (column.inferred_type, field.data_type) != (
        "integer", "number",
    ):
        issues.append(f"Expected type {field.data_type}, found {column.inferred_type}.")
    for label in ("unit", "currency"):
        expected = getattr(field, label)
        detected = getattr(column, label)
        if expected and not detected:
            issues.append(f"The expected {label} {expected} could not be verified from the source.")
        elif expected and detected.casefold() != expected.casefold():
            issues.append(f"Expected {label} {expected}, found {detected}.")
    return issues


def candidate(column: ProfileColumn, field: FieldOption, method: MatchMethod,
              confidence: float, reason: str) -> MappingCandidate:
    return MappingCandidate(field=field, match_method=method, confidence=confidence, reason=reason,
                            validation_issues=validation_issues(column, field))


def semantic_suggestions(
    matcher: SemanticMatcher, column: ProfileColumn, sub_sector_id: str,
    options: dict[str, FieldOption],
) -> list[MappingCandidate]:
    # An adapter can fail independently of the exact and alias workflow.
    try:
        ranked = sorted(matcher(column, sub_sector_id, tuple(options.values())),
                        key=lambda match: (-match.confidence, match.field_code))
        suggestions = {}
        for match in ranked:
            if match.field_code in options and 0 <= match.confidence <= 1 and match.reason.strip():
                suggestions.setdefault(match.field_code, candidate(
                    column, options[match.field_code], "semantic", match.confidence, match.reason,
                ))
        return list(suggestions.values())
    except Exception:
        logger.exception("Semantic field suggestions were unavailable.")
        return []


def propose_mappings(
    run_id: str, columns: list[ProfileColumn], fields: list[CatalogField], sub_sector_id: str,
    matcher: SemanticMatcher | None,
) -> list[ColumnMapping]:
    exact = defaultdict(dict)
    aliases = defaultdict(dict)
    options = {}
    for field in fields:
        option = field_option(field)
        options[field.field_code] = option
        for name in (field.field_code, field.display_name):
            exact[normalized_header(name)][field.field_code] = option
        for alias in field.aliases:
            if not alias.sub_sector_ids or sub_sector_id in alias.sub_sector_ids:
                aliases[normalized_header(alias.name)][field.field_code] = option
    result = []
    for index, column in enumerate(columns):
        name = column.normalized_name
        candidates = [
            candidate(column, item, "exact", 1.0, "Matches the canonical field code or name.")
            for item in exact.get(name, {}).values()
        ] if name else []
        if not candidates and name:
            candidates = [
                candidate(column, item, "alias", 1.0, "Matches a registered alias for this sub-sector.")
                for item in aliases.get(name, {}).values()
            ]
        if not candidates and matcher and options:
            candidates = semantic_suggestions(matcher, column, sub_sector_id, options)
        result.append(suggest_column(run_id, index, column, candidates))

    selected = Counter(item.selected_field.field_code for item in result if item.eligible_for_use)
    for item in result:
        if item.eligible_for_use and selected[item.selected_field.field_code] > 1:
            item.status = "needs_confirmation"
            item.selected_field = None
            item.eligible_for_use = False
            item.reason = "More than one source column matches this canonical field. Choose one."
    return result


def suggest_column(run_id: str, index: int, column: ProfileColumn,
                   candidates: list[MappingCandidate]) -> ColumnMapping:
    mapping = ColumnMapping(
        column_id=str(uuid5(UUID(run_id), str(index))), source_header=column.name,
        normalized_header=column.normalized_name, inferred_type=column.inferred_type,
        sample_values=column.sample_values, candidates=candidates,
        status="unmapped", reason="No canonical field matched this source header.",
    )
    if not candidates:
        return mapping

    best = candidates[0]
    mapping.suggested_field = best.field
    mapping.match_method = best.match_method
    mapping.confidence = best.confidence
    mapping.validation_issues = best.validation_issues
    if len(candidates) > 1:
        mapping.status = "needs_confirmation"
        mapping.reason = "Multiple canonical fields matched. Choose a field or leave the column unmapped."
    elif best.match_method == "semantic":
        mapping.status = "needs_confirmation"
        mapping.reason = best.reason
    elif best.validation_issues:
        mapping.status = "validation_warning"
        mapping.reason = best.reason
    else:
        mapping.status = "auto_mapped"
        mapping.selected_field = best.field
        mapping.reason = best.reason
        mapping.eligible_for_use = True
    return mapping
