"""Request schemas for the ingest endpoint. Response bodies reuse the
domain models directly (`ScoreResult`, `Candidate`) rather than duplicating
their shape here.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from ..domain.metadata import MetadataType


class NodePayload(BaseModel):
    label: str
    data: dict[str, Any]


class RelationshipPayload(BaseModel):
    from_id: str
    type: str
    to_id: str
    metadata_type: MetadataType
    source: str
    confidence: float | None = None
    relationship_strength: float = 1.0
    evidence: str | None = None
    active: bool = True
    last_verified_at: str | None = None


class IngestRequest(BaseModel):
    nodes: list[NodePayload] = []
    relationships: list[RelationshipPayload] = []


class IngestResponse(BaseModel):
    nodes_ingested: int
    relationships_ingested: int


class HealthResponse(BaseModel):
    status: str
