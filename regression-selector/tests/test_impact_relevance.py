"""Spec §11: Impact Relevance channels, strongest-valid-path-per-channel."""

from __future__ import annotations

from regression_selector.domain.metadata import MetadataType
from regression_selector.domain.models import Candidate, EvidencePath
from regression_selector.scoring.impact_relevance import compute_impact_relevance


def _path(channel: str, strength: float) -> EvidencePath:
    return EvidencePath(
        channel=channel,
        node_ids=["CHG-1", "TC-1"],
        relationship_types=["MODIFIES"],
        strength=strength,
        confidence=strength,
        metadata_types=[MetadataType.OBSERVED],
    )


def test_no_evidence_scores_zero(scoring_config):
    candidate = Candidate(
        release_id="REL-1", change_id="CHG-1", test_id="TC-1", impact_paths=[]
    )
    score, breakdown = compute_impact_relevance(candidate, scoring_config)
    assert score == 0.0
    assert all(v == 0.0 for v in breakdown.values())


def test_all_channels_at_full_strength_scores_100(scoring_config):
    paths = [_path(channel, 1.0) for channel in scoring_config.impact_relevance_weights]
    candidate = Candidate(
        release_id="REL-1", change_id="CHG-1", test_id="TC-1", impact_paths=paths
    )
    score, _ = compute_impact_relevance(candidate, scoring_config)
    assert score == 100.0


def test_only_requirement_channel_caps_at_its_weight(scoring_config):
    candidate = Candidate(
        release_id="REL-1",
        change_id="CHG-1",
        test_id="TC-1",
        impact_paths=[_path("requirement", 1.0)],
    )
    score, breakdown = compute_impact_relevance(candidate, scoring_config)
    expected = scoring_config.impact_relevance_weights["requirement"] * 100
    assert score == round(expected, 2)
    assert breakdown["requirement"] == 1.0
    assert breakdown["technical"] == 0.0


def test_strongest_path_wins_within_a_channel(scoring_config):
    candidate = Candidate(
        release_id="REL-1",
        change_id="CHG-1",
        test_id="TC-1",
        impact_paths=[_path("requirement", 0.4), _path("requirement", 0.9)],
    )
    _, breakdown = compute_impact_relevance(candidate, scoring_config)
    assert breakdown["requirement"] == 0.9
