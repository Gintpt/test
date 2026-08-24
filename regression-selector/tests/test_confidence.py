"""Spec §14: Candidate Confidence -- "Observed direct traceability should
be stronger than AI-only semantic evidence." """

from __future__ import annotations

import pytest

from regression_selector.domain.metadata import MetadataType
from regression_selector.domain.models import Relationship
from regression_selector.scoring.confidence import edge_reliability, path_confidence


def _rel(metadata_type: MetadataType, strength: float = 1.0, confidence=None) -> Relationship:
    return Relationship(
        from_id="a",
        type="MODIFIES",
        to_id="b",
        metadata_type=metadata_type,
        source="test",
        relationship_strength=strength,
        confidence=confidence,
        evidence="evidence text" if metadata_type is MetadataType.AI_INFERRED else None,
    )


def test_observed_direct_path_beats_ai_inferred_path(scoring_config):
    observed_path = [_rel(MetadataType.OBSERVED), _rel(MetadataType.OBSERVED)]
    ai_path = [
        _rel(MetadataType.AI_INFERRED, confidence=0.6),
        _rel(MetadataType.AI_INFERRED, confidence=0.6),
    ]
    assert path_confidence(observed_path, scoring_config) > path_confidence(
        ai_path, scoring_config
    )


def test_ai_inferred_reliability_uses_edge_confidence_not_a_constant(scoring_config):
    rel = _rel(MetadataType.AI_INFERRED, confidence=0.42)
    assert edge_reliability(rel, scoring_config) == 0.42


def test_longer_path_has_lower_confidence_than_shorter_equally_reliable_path(
    scoring_config,
):
    short_path = [_rel(MetadataType.OBSERVED)]
    long_path = [
        _rel(MetadataType.OBSERVED),
        _rel(MetadataType.OBSERVED),
        _rel(MetadataType.OBSERVED),
    ]
    assert path_confidence(long_path, scoring_config) < path_confidence(
        short_path, scoring_config
    )


def test_empty_path_has_zero_confidence(scoring_config):
    assert path_confidence([], scoring_config) == 0.0


def test_ai_inferred_relationship_without_confidence_is_rejected():
    with pytest.raises(ValueError):
        Relationship(
            from_id="a",
            type="MODIFIES",
            to_id="b",
            metadata_type=MetadataType.AI_INFERRED,
            source="test",
            evidence="some evidence",
        )
