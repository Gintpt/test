"""Spec §13: Test Risk factors."""

from __future__ import annotations

from regression_selector.scoring.test_risk import compute_test_risk


def test_matches_spec_example_test_case(example_graph, scoring_config):
    test = example_graph.get_test_case("TC-101")
    assert compute_test_risk(test, scoring_config) == 59.75


def test_zero_risk_test_case_scores_zero(scoring_config):
    from regression_selector.domain.metadata import MetadataType, Provenance
    from regression_selector.domain.models import TestCase

    def _obs():
        return Provenance(metadata_type=MetadataType.OBSERVED, source="test")

    test = TestCase(
        id="TC-0",
        test_id="TC-0",
        business_criticality=0,
        product_failure_rate=0,
        defect_detection_score=0,
        escaped_defect_score=0,
        coverage_uniqueness_score=0,
        flakiness_rate=0,
        avg_duration_sec=0,
        mandatory_flag=False,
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
    assert compute_test_risk(test, scoring_config) == 0.0
