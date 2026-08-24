"""Metadata provenance shared by every graph node field and relationship.

Spec references
----------------
§8  Metadata rules:
    - Observed metadata comes directly from authoritative sources.
    - Derived metadata is deterministic and reproducible.
    - AI-inferred metadata must always carry confidence and evidence, and
      must never directly become the final score.
§22 MVP acceptance criteria:
    - "Every scoring-relevant field has a source and metadata type."
    - "AI-inferred relationships contain confidence and evidence."
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, model_validator


class MetadataType(str, Enum):
    OBSERVED = "Observed"
    DERIVED = "Derived"
    AI_INFERRED = "AI-inferred"


class Provenance(BaseModel):
    """Source + metadata type for a single scoring-relevant field or edge.

    AI-inferred provenance must carry both `confidence` and `evidence`
    (spec §8, §22) -- enforced below rather than left to callers.
    """

    metadata_type: MetadataType
    source: str = Field(..., min_length=1)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    evidence: str | None = None
    last_verified_at: str | None = None

    @model_validator(mode="after")
    def _ai_inferred_requires_confidence_and_evidence(self) -> Provenance:
        if self.metadata_type is MetadataType.AI_INFERRED:
            if self.confidence is None:
                raise ValueError(
                    "AI-inferred provenance must carry a confidence value (spec §8/§22)"
                )
            if not self.evidence:
                raise ValueError(
                    "AI-inferred provenance must carry evidence (spec §8/§22)"
                )
        return self


class ScoredField(BaseModel):
    """A scoring-relevant field value paired with its provenance.

    Using this wrapper for every scoring-relevant node attribute is what
    lets the pipeline satisfy "every scoring-relevant field has a source
    and metadata type" (spec §22) structurally, instead of by convention.
    """

    value: float | int | str | bool
    provenance: Provenance
