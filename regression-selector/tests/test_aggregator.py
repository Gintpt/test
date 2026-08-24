"""Spec §9 + §22 acceptance criterion: "Exactly one merged candidate is
produced per Change + TestCase pair." """

from __future__ import annotations

from regression_selector.candidates.aggregator import merge_paths_into_candidates
from regression_selector.domain.metadata import MetadataType
from regression_selector.domain.models import EvidencePath


def _path(channel: str, test_id: str) -> EvidencePath:
    return EvidencePath(
        channel=channel,
        node_ids=["CHG-1", "X", test_id],
        relationship_types=["A", "B"],
        strength=1.0,
        confidence=1.0,
        metadata_types=[MetadataType.OBSERVED, MetadataType.OBSERVED],
    )


def test_multiple_paths_to_same_test_merge_into_one_candidate():
    paths = [
        _path("requirement", "TC-1"),
        _path("technical", "TC-1"),
        _path("historical", "TC-1"),
    ]
    candidates = merge_paths_into_candidates("REL-1", "CHG-1", paths)

    assert len(candidates) == 1
    candidate = candidates[0]
    assert candidate.test_id == "TC-1"
    assert len(candidate.impact_paths) == 3
    assert set(candidate.evidence_channels) == {"requirement", "technical", "historical"}


def test_different_tests_produce_different_candidates():
    paths = [_path("requirement", "TC-1"), _path("requirement", "TC-2")]
    candidates = merge_paths_into_candidates("REL-1", "CHG-1", paths)

    assert {c.test_id for c in candidates} == {"TC-1", "TC-2"}
    assert len({c.candidate_id for c in candidates}) == 2


def test_candidate_id_is_deterministic():
    paths = [_path("requirement", "TC-1")]
    candidate = merge_paths_into_candidates("REL-1", "CHG-1", paths)[0]
    assert candidate.candidate_id == "REL-1|CHG-1|TC-1"
