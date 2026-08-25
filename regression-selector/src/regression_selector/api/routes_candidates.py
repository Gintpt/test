"""Candidate selection endpoints: pipeline steps 5-12 (spec §19), triggered
on demand rather than only via a batch job -- fitting the "REST API
service" delivery shape so other systems (CI, a release dashboard) can
request ranked candidates for a release.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..domain.models import ScoreResult
from ..graph.repository import GraphRepository
from ..persistence.sqlite_store import ResultStore
from ..pipeline.service import RegressionSelectionService
from ..scoring.config import ScoringConfig
from .deps import get_graph_repository, get_result_store, get_scoring_config

router = APIRouter(tags=["candidates"])


@router.post(
    "/releases/{release_id}/select",
    response_model=list[ScoreResult],
)
def select_candidates(
    release_id: str,
    graph: GraphRepository = Depends(get_graph_repository),
    config: ScoringConfig = Depends(get_scoring_config),
    store: ResultStore = Depends(get_result_store),
) -> list[ScoreResult]:
    if graph.get_release(release_id) is None:
        raise HTTPException(status_code=404, detail=f"unknown release {release_id!r}")

    service = RegressionSelectionService(graph, config, store)
    return service.select_for_release(release_id)


@router.get(
    "/candidates/{release_id}/{change_id}/{test_id}",
    response_model=ScoreResult,
)
def get_candidate(
    release_id: str,
    change_id: str,
    test_id: str,
    store: ResultStore = Depends(get_result_store),
) -> ScoreResult:
    result = store.latest_for_candidate(release_id, change_id, test_id)
    if result is None:
        raise HTTPException(status_code=404, detail="candidate not found")
    return result


@router.get(
    "/releases/{release_id}/candidates",
    response_model=list[ScoreResult],
)
def list_candidates(
    release_id: str,
    store: ResultStore = Depends(get_result_store),
) -> list[ScoreResult]:
    return store.list_latest_for_release(release_id)
