from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response, status

from app.schemas.dataset import ErrorResponse
from app.schemas.mapping import FieldOption, MappingRequest, MappingRun, ReviewEvent, ReviewRequest
from app.services import mapping
from app.services.matching import SemanticMatcher

router = APIRouter(
    prefix="/api", tags=["column mapping"],
    responses={code: {"model": ErrorResponse} for code in (404, 409, 422, 500, 503)},
)


def get_semantic_matcher() -> SemanticMatcher | None:
    """Integration point for the team's semantic matching provider."""
    return None


@router.post("/datasets/{dataset_id}/mapping-runs", response_model=MappingRun,
             status_code=status.HTTP_201_CREATED, responses={200: {"model": MappingRun}})
def start_mapping_run(
    dataset_id: str, request: MappingRequest, response: Response,
    matcher: Annotated[SemanticMatcher | None, Depends(get_semantic_matcher)],
) -> MappingRun:
    run, created = mapping.start_mapping(dataset_id, request.sub_sector_id, matcher)
    response.headers["Location"] = f"/api/mapping-runs/{run.mapping_run_id}"
    if not created:
        response.status_code = status.HTTP_200_OK
    return run


@router.get("/datasets/{dataset_id}/mapping-runs", response_model=MappingRun)
def get_current_mapping_run(
    dataset_id: str, response: Response, sub_sector_id: Annotated[str, Query(min_length=1)],
) -> MappingRun:
    response.headers["Cache-Control"] = "no-store"
    return mapping.read_current_mapping(dataset_id, sub_sector_id)


@router.get("/mapping-runs/{run_id}", response_model=MappingRun)
def get_mapping_run(run_id: str, response: Response) -> MappingRun:
    response.headers["Cache-Control"] = "no-store"
    return mapping.read_mapping(run_id)


@router.get("/mapping-runs/{run_id}/fields", response_model=list[FieldOption])
def get_mapping_fields(run_id: str) -> list[dict[str, Any]]:
    state = mapping.require_run(run_id)
    return list(state["fields"].values())


@router.get("/mapping-runs/{run_id}/decisions", response_model=list[ReviewEvent])
def get_mapping_decisions(run_id: str, response: Response) -> list[dict[str, Any]]:
    response.headers["Cache-Control"] = "no-store"
    return mapping.require_run(run_id)["decisions"]


@router.patch("/mapping-runs/{run_id}/columns/{column_id}", response_model=MappingRun)
def review_source_column(run_id: str, column_id: str, request: ReviewRequest) -> MappingRun:
    return mapping.review_mapping(run_id, column_id, request)
