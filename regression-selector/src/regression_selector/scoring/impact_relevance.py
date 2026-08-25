"""Impact Relevance (spec §11).

"Within each channel, use the strongest valid path for the MVP to reduce
correlated-evidence double counting. Convert the weighted 0-1 result to
0-100."
"""

from __future__ import annotations

from ..domain.models import Candidate
from .config import ScoringConfig


def compute_impact_relevance(
    candidate: Candidate, config: ScoringConfig
) -> tuple[float, dict[str, float]]:
    """Returns (0-100 impact relevance score, per-channel 0-1 strength)."""
    channel_strength: dict[str, float] = {}
    for channel in config.impact_relevance_weights:
        strengths = [p.strength for p in candidate.impact_paths if p.channel == channel]
        channel_strength[channel] = max(strengths, default=0.0)

    weighted_0_1 = sum(
        config.impact_relevance_weights[channel] * strength
        for channel, strength in channel_strength.items()
    )
    return round(weighted_0_1 * 100, 2), channel_strength
