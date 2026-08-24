"""Merge multi-path evidence into one Candidate per Change + TestCase pair.

Spec §9: "Multiple paths to the same Change + TestCase pair are merged into
one candidate." Spec §22 acceptance criterion: "Exactly one merged candidate
is produced per Change + TestCase pair."
"""

from __future__ import annotations

from ..domain.models import Candidate, EvidencePath


def merge_paths_into_candidates(
    release_id: str, change_id: str, paths: list[EvidencePath]
) -> list[Candidate]:
    """Group paths (all originating at `change_id`) by their terminal
    TestCase node and return one Candidate per distinct test_id."""
    by_test_id: dict[str, list[EvidencePath]] = {}
    for path in paths:
        test_id = path.node_ids[-1]
        by_test_id.setdefault(test_id, []).append(path)

    return [
        Candidate(
            release_id=release_id,
            change_id=change_id,
            test_id=test_id,
            impact_paths=test_paths,
        )
        for test_id, test_paths in by_test_id.items()
    ]
