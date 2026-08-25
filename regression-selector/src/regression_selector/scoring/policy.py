"""Policy Engine: selection thresholds (spec §18) and mandatory overrides.

Spec §22 acceptance criterion: "Mandatory tests cannot be suppressed by a
low calculated score." The policy engine is the single place that
enforces this -- a mandatory test always resolves to MUST_RUN/P1
regardless of its calculated Final Score, matching the architecture's
"Policy Engine" stage applied after scoring (spec §3, §19 step 10).
"""

from __future__ import annotations

from .config import ScoringConfig


def decide(
    final_score: float, mandatory_flag: bool, config: ScoringConfig
) -> tuple[str, str]:
    if mandatory_flag:
        return "MUST_RUN", "P1"
    for band in config.thresholds_sorted_desc:
        if final_score >= band.min_score:
            return band.decision, band.priority
    # thresholds always include a min_score: 0 catch-all band, so this is
    # unreachable in practice; kept as an explicit safety net.
    return "SKIP", "NOT_SELECTED"
