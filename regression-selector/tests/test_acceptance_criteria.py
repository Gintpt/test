"""Spec §22 MVP acceptance criteria, each mapped to a concrete assertion.

Criteria already exercised in depth by other test files are only smoke-
checked here; see test_metadata_validation.py, test_aggregator.py,
test_pipeline_end_to_end.py for the detailed coverage.
"""

from __future__ import annotations

import copy

from regression_selector.persistence.sqlite_store import ResultStore
from regression_selector.pipeline.service import RegressionSelectionService


def test_every_candidate_exposes_all_four_score_dimensions(example_graph, scoring_config):
    """Spec §22: "Each candidate exposes Impact Relevance, Change Risk,
    Test Risk and Candidate Confidence." """
    service = RegressionSelectionService(example_graph, scoring_config)
    result = service.select_for_release("REL-6.8.1")[0]
    for field in (
        "impact_relevance",
        "change_risk",
        "test_risk",
        "candidate_confidence",
    ):
        assert getattr(result, field) is not None


def test_final_score_is_reproducible_from_stored_inputs_and_model_version(
    example_graph, scoring_config
):
    """Spec §22: "Final Score is reproducible from stored inputs and
    model version." """
    from regression_selector.domain.models import ScoreBreakdown
    from regression_selector.scoring.final_score import compute_final_score

    service = RegressionSelectionService(example_graph, scoring_config)
    result = service.select_for_release("REL-6.8.1")[0]

    recomputed = compute_final_score(
        ScoreBreakdown(
            impact_relevance=result.impact_relevance,
            change_risk=result.change_risk,
            test_risk=result.test_risk,
            candidate_confidence=result.candidate_confidence,
            penalty=result.penalty,
        ),
        scoring_config,
    )
    assert recomputed == result.final_score
    assert result.model_version == scoring_config.model_version


def test_historical_results_survive_a_scoring_config_change(
    example_graph, scoring_config, tmp_path
):
    """Spec §22: "Historical results remain reproducible after scoring
    configuration changes." An old row's stored final_score/model_version
    must never be rewritten by a later run under a different config."""
    store = ResultStore(tmp_path / "results.db")
    original_service = RegressionSelectionService(example_graph, scoring_config, store)
    original_result = original_service.select_for_release("REL-6.8.1")[0]

    changed_config = scoring_config.model_copy(deep=True)
    changed_config.model_version = "regression-score-v2.0-test"
    changed_config.final_score_weights = {
        "impact_relevance": 0.25,
        "change_risk": 0.25,
        "test_risk": 0.25,
        "candidate_confidence": 0.25,
    }
    new_service = RegressionSelectionService(
        copy.deepcopy(example_graph), changed_config, store
    )
    new_service.select_for_release("REL-6.8.1")

    history = store.history_for_candidate("REL-6.8.1", "CHG-3421", "TC-101")
    assert len(history) == 2
    assert history[0].model_version == scoring_config.model_version
    assert history[0].final_score == original_result.final_score
    assert history[1].model_version == "regression-score-v2.0-test"

    store.close()


def test_mandatory_test_cannot_be_suppressed_by_a_low_score(example_graph, scoring_config):
    """Spec §22: "Mandatory tests cannot be suppressed by a low calculated
    score." """
    change = example_graph.get_node("CHG-3421")
    # Tank every scoring-relevant input so the calculated score would
    # normally fall well under the SKIP threshold.
    change.technical_complexity_score = 0
    change.business_criticality = "LOW"
    change.security_impact = "LOW"

    test = example_graph.get_node("TC-101")
    test.mandatory_flag = True
    test.business_criticality = 0
    test.product_failure_rate = 0
    test.defect_detection_score = 0
    test.escaped_defect_score = 0
    test.coverage_uniqueness_score = 0

    service = RegressionSelectionService(example_graph, scoring_config)
    result = service.select_for_release("REL-6.8.1")[0]

    assert result.decision == "MUST_RUN"
    assert result.priority == "P1"
