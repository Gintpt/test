"""Final Score (spec §10):

Final Score = 0.40 x Impact Relevance + 0.30 x Change Risk
            + 0.20 x Test Risk + 0.10 x Candidate Confidence - Penalties
"""

from __future__ import annotations

from ..domain.models import ScoreBreakdown
from .config import ScoringConfig


def compute_final_score(breakdown: ScoreBreakdown, config: ScoringConfig) -> float:
    weights = config.final_score_weights
    raw = (
        weights["impact_relevance"] * breakdown.impact_relevance
        + weights["change_risk"] * breakdown.change_risk
        + weights["test_risk"] * breakdown.test_risk
        + weights["candidate_confidence"] * breakdown.candidate_confidence
        - breakdown.penalty
    )
    return round(max(0.0, raw), 2)
