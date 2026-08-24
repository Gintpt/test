"""Spec §10, §17, §20: the Final Score formula, verified against the
spec's own worked example numbers (Impact Relevance 82, Change Risk 71,
Test Risk 76, Candidate Confidence 97, Penalty 0 -> Final Score 79.0)."""

from __future__ import annotations

from regression_selector.domain.models import ScoreBreakdown
from regression_selector.scoring.final_score import compute_final_score


def test_matches_spec_worked_example(scoring_config):
    breakdown = ScoreBreakdown(
        impact_relevance=82,
        change_risk=71,
        test_risk=76,
        candidate_confidence=97,
        penalty=0,
    )
    assert compute_final_score(breakdown, scoring_config) == 79.0


def test_penalty_is_subtracted_after_weighting(scoring_config):
    no_penalty = ScoreBreakdown(
        impact_relevance=82,
        change_risk=71,
        test_risk=76,
        candidate_confidence=97,
        penalty=0,
    )
    with_penalty = ScoreBreakdown(
        impact_relevance=82,
        change_risk=71,
        test_risk=76,
        candidate_confidence=97,
        penalty=15,
    )
    assert compute_final_score(with_penalty, scoring_config) == (
        compute_final_score(no_penalty, scoring_config) - 15
    )


def test_final_score_never_negative(scoring_config):
    breakdown = ScoreBreakdown(
        impact_relevance=0,
        change_risk=0,
        test_risk=0,
        candidate_confidence=0,
        penalty=15,
    )
    assert compute_final_score(breakdown, scoring_config) == 0.0
