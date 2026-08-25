"""Spec §16/§17/§19/§20: run the full pipeline against the worked example
graph and check the shape and values of the result."""

from __future__ import annotations

from regression_selector.persistence.sqlite_store import ResultStore
from regression_selector.pipeline.service import RegressionSelectionService


def test_end_to_end_matches_worked_example_and_decision(example_graph, scoring_config):
    service = RegressionSelectionService(example_graph, scoring_config)
    results = service.select_for_release("REL-6.8.1")

    assert len(results) == 1
    result = results[0]
    assert (result.release_id, result.change_id, result.test_id) == (
        "REL-6.8.1",
        "CHG-3421",
        "TC-101",
    )
    # Deterministic values derived from the worked-example graph's own
    # field values (see test_change_risk / test_test_risk / test_confidence
    # / test_impact_relevance for the per-dimension breakdown).
    assert result.impact_relevance == 85.0
    assert result.change_risk == 49.16
    assert result.test_risk == 59.75
    assert result.candidate_confidence == 95.0
    assert result.penalty == 0.0
    assert result.final_score == 70.2
    # Spec §17: "Example decision: 70-84 = Recommended."
    assert result.decision == "RECOMMENDED"
    assert result.priority == "P2"
    assert result.strongest_evidence is not None
    assert "PAY-142-AC03" in result.strongest_evidence
    assert set(result.evidence_channels) <= {
        "requirement",
        "technical",
        "historical",
        "dependency",
        "semantic",
    }


def test_result_is_persisted_and_reproducible(example_graph, scoring_config, tmp_path):
    store = ResultStore(tmp_path / "results.db")
    service = RegressionSelectionService(example_graph, scoring_config, store)
    results = service.select_for_release("REL-6.8.1")

    stored = store.latest_for_candidate("REL-6.8.1", "CHG-3421", "TC-101")
    assert stored is not None
    assert stored.final_score == results[0].final_score
    assert stored.model_version == scoring_config.model_version
    store.close()


def test_mandatory_flag_forces_must_run(example_graph, scoring_config):
    test = example_graph.get_node("TC-101")
    test.mandatory_flag = True

    service = RegressionSelectionService(example_graph, scoring_config)
    result = service.select_for_release("REL-6.8.1")[0]

    assert result.decision == "MUST_RUN"
    assert result.priority == "P1"
