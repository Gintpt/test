"""Candidate Confidence (spec §14).

"Path confidence is based on relationship reliability, relationship
strength, path type and distance. Observed direct traceability should be
stronger than AI-only semantic evidence."
"""

from __future__ import annotations

from ..domain.models import Candidate, Relationship
from .config import ScoringConfig


def edge_reliability(relationship: Relationship, config: ScoringConfig) -> float:
    """Reliability of one edge, by its metadata type.

    Observed/Derived use fixed constants from config. AI-inferred uses the
    edge's own `confidence` value -- never a fixed constant -- per spec §8
    ("AI-inferred metadata must always carry confidence... LLM output must
    not directly become the final score" without being weighted down).
    """
    fixed = config.confidence_reliability_by_metadata_type.get(
        relationship.metadata_type.value
    )
    if fixed is not None:
        return fixed
    if relationship.confidence is None:
        raise ValueError(
            f"AI-inferred relationship {relationship.from_id}->{relationship.to_id} "
            "has no confidence value"
        )
    return relationship.confidence


def path_confidence(
    relationships: list[Relationship], config: ScoringConfig
) -> float:
    """0-1 confidence for one traversal path (a list of edges, in order)."""
    if not relationships:
        return 0.0
    reliability_product = 1.0
    for rel in relationships:
        reliability_product *= edge_reliability(rel, config) * rel.relationship_strength
    hops = len(relationships)
    decay = config.confidence_distance_decay ** max(hops - 1, 0)
    return max(0.0, min(1.0, reliability_product * decay))


def compute_candidate_confidence(candidate: Candidate) -> float:
    """0-100 Candidate Confidence: the strongest path's confidence found
    across all channels (spec §14 example: a high-confidence direct path
    dominates)."""
    if not candidate.impact_paths:
        return 0.0
    best = max(path.confidence for path in candidate.impact_paths)
    return round(best * 100, 2)
