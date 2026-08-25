"""Spec §18 selection thresholds + §22 mandatory-test override."""

from __future__ import annotations

import pytest

from regression_selector.scoring.policy import decide


@pytest.mark.parametrize(
    "score,decision,priority",
    [
        (100, "MUST_RUN", "P1"),
        (85, "MUST_RUN", "P1"),
        (84.9, "RECOMMENDED", "P2"),
        (70, "RECOMMENDED", "P2"),
        (69.9, "OPTIONAL", "P3"),
        (50, "OPTIONAL", "P3"),
        (49.9, "SKIP", "NOT_SELECTED"),
        (0, "SKIP", "NOT_SELECTED"),
    ],
)
def test_threshold_boundaries(scoring_config, score, decision, priority):
    assert decide(score, mandatory_flag=False, config=scoring_config) == (
        decision,
        priority,
    )


def test_mandatory_test_is_never_suppressed_even_with_a_zero_score(scoring_config):
    assert decide(0.0, mandatory_flag=True, config=scoring_config) == ("MUST_RUN", "P1")
