"""Spec §15 penalty bands.

Flakiness: 0 <=2%; -3 at 2-5%; -7 at 5-10%; -15 >10%
Execution duration: 0 <1m; -2 1-5m; -5 5-15m; -8 15-30m; -12 >30m
"""

from __future__ import annotations

import pytest

from regression_selector.domain.metadata import MetadataType, Provenance
from regression_selector.domain.models import TestCase
from regression_selector.scoring.penalties import compute_penalty


def _obs():
    return Provenance(metadata_type=MetadataType.OBSERVED, source="test")


def _test_case(flakiness_rate: float, avg_duration_sec: float) -> TestCase:
    return TestCase(
        id="TC-X",
        test_id="TC-X",
        business_criticality=0,
        product_failure_rate=0,
        defect_detection_score=0,
        escaped_defect_score=0,
        coverage_uniqueness_score=0,
        flakiness_rate=flakiness_rate,
        avg_duration_sec=avg_duration_sec,
        provenance={
            k: _obs()
            for k in (
                "business_criticality",
                "product_failure_rate",
                "defect_detection_score",
                "escaped_defect_score",
                "coverage_uniqueness_score",
                "flakiness_rate",
                "avg_duration_sec",
                "mandatory_flag",
            )
        },
    )


@pytest.mark.parametrize(
    "flakiness_rate,expected",
    [(0.0, 0), (0.02, 0), (0.03, 3), (0.05, 3), (0.06, 7), (0.10, 7), (0.11, 15)],
)
def test_flakiness_penalty_bands(scoring_config, flakiness_rate, expected):
    test = _test_case(flakiness_rate=flakiness_rate, avg_duration_sec=0)
    assert compute_penalty(test, scoring_config) == expected


@pytest.mark.parametrize(
    "avg_duration_sec,expected",
    [(30, 0), (60, 0), (61, 2), (300, 2), (301, 5), (900, 5), (901, 8), (1800, 8), (1801, 12)],
)
def test_duration_penalty_bands(scoring_config, avg_duration_sec, expected):
    test = _test_case(flakiness_rate=0.0, avg_duration_sec=avg_duration_sec)
    assert compute_penalty(test, scoring_config) == expected


def test_penalties_stack(scoring_config):
    test = _test_case(flakiness_rate=0.11, avg_duration_sec=1801)
    assert compute_penalty(test, scoring_config) == 27
