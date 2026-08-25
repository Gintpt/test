"""Ingestion endpoint: pipeline steps 2-4 (spec §19) -- observed change
metadata, derived metadata and Knowledge Graph node/relationship
resolution all land here as a generic node/relationship upsert. Real
source-system connectors (Jira/ADO, Git, OpenAPI diff, CI/CD, defect
systems) are out of scope for this MVP; they would call this same
endpoint (or the repository directly) after normalizing their payloads.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..domain.models import NODE_TYPES, Relationship
from ..graph.repository import GraphRepository
from .deps import get_graph_repository
from .schemas import IngestRequest, IngestResponse

router = APIRouter(prefix="/graph", tags=["ingest"])


@router.post("/ingest", response_model=IngestResponse, status_code=201)
def ingest(
    payload: IngestRequest,
    graph: GraphRepository = Depends(get_graph_repository),
) -> IngestResponse:
    for node_payload in payload.nodes:
        node_cls = NODE_TYPES.get(node_payload.label)
        if node_cls is None:
            raise HTTPException(
                status_code=422, detail=f"unknown node label: {node_payload.label!r}"
            )
        try:
            node = node_cls.model_validate(node_payload.data)
        except Exception as exc:  # pydantic ValidationError etc.
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        graph.add_node(node)

    for rel_payload in payload.relationships:
        try:
            relationship = Relationship.model_validate(rel_payload.model_dump())
        except Exception as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        try:
            graph.add_relationship(relationship)
        except KeyError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return IngestResponse(
        nodes_ingested=len(payload.nodes),
        relationships_ingested=len(payload.relationships),
    )
