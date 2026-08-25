"""Spec §8 metadata rules + §22 acceptance criteria:
- "Every scoring-relevant field has a source and metadata type."
- "AI-inferred relationships contain confidence and evidence."
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from regression_selector.domain.metadata import MetadataType, Provenance
from regression_selector.domain.models import Change, Relationship


def test_ai_inferred_provenance_without_confidence_is_rejected():
    with pytest.raises(ValidationError):
        Provenance(
            metadata_type=MetadataType.AI_INFERRED,
            source="LLM classifier",
            evidence="some evidence",
        )


def test_ai_inferred_provenance_without_evidence_is_rejected():
    with pytest.raises(ValidationError):
        Provenance(
            metadata_type=MetadataType.AI_INFERRED,
            source="LLM classifier",
            confidence=0.8,
        )


def test_ai_inferred_provenance_with_both_is_accepted():
    prov = Provenance(
        metadata_type=MetadataType.AI_INFERRED,
        source="LLM classifier",
        confidence=0.8,
        evidence="semantic similarity 0.8",
    )
    assert prov.confidence == 0.8


def test_change_node_missing_provenance_for_a_scoring_field_is_rejected():
    with pytest.raises(ValidationError):
        Change(
            id="CHG-1",
            change_id="CHG-1",
            business_criticality="HIGH",
            files_changed=1,
            lines_changed=1,
            components_changed=1,
            technical_complexity_score=1,
            breaking_change=False,
            security_impact="LOW",
            provenance={
                # missing every other scoring-relevant field's provenance
                "business_criticality": Provenance(
                    metadata_type=MetadataType.OBSERVED, source="Jira"
                ),
            },
        )


def test_ai_inferred_relationship_requires_confidence_and_evidence():
    with pytest.raises(ValidationError):
        Relationship(
            from_id="CHG-1",
            type="AI_SEMANTIC_LINK",
            to_id="TC-1",
            metadata_type=MetadataType.AI_INFERRED,
            source="LLM",
        )

    # valid once both are present
    Relationship(
        from_id="CHG-1",
        type="AI_SEMANTIC_LINK",
        to_id="TC-1",
        metadata_type=MetadataType.AI_INFERRED,
        source="LLM",
        confidence=0.7,
        evidence="semantic similarity between change description and test title",
    )
