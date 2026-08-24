"""Spec §12: Change Risk factors, weighted and normalized to 0-100."""

from __future__ import annotations

from regression_selector.domain.metadata import MetadataType, Provenance
from regression_selector.domain.models import Change
from regression_selector.scoring.change_risk import compute_change_risk


def _observed(source: str = "test") -> Provenance:
    return Provenance(metadata_type=MetadataType.OBSERVED, source=source)


def _change(**overrides) -> Change:
    defaults = dict(
        id="CHG-1",
        change_id="CHG-1",
        business_criticality="LOW",
        files_changed=0,
        lines_changed=0,
        components_changed=0,
        technical_complexity_score=0,
        breaking_change=False,
        security_impact="LOW",
        provenance={
            "business_criticality": _observed(),
            "files_changed": _observed(),
            "lines_changed": _observed(),
            "components_changed": _observed(),
            "technical_complexity_score": _observed(),
            "breaking_change": _observed(),
            "security_impact": _observed(),
        },
    )
    defaults.update(overrides)
    return Change.model_validate(defaults)


def test_zero_magnitude_low_everything_scores_low(empty_graph, scoring_config):
    change = _change()
    empty_graph.add_node(change)
    risk = compute_change_risk(empty_graph, change, scoring_config)
    # LOW criticality (25) * 0.25 + LOW security (20) * 0.10, everything else 0
    expected = (
        scoring_config.change_risk_weights["business_criticality"]
        * scoring_config.criticality_scale["LOW"]
        + scoring_config.change_risk_weights["financial_security_impact"]
        * scoring_config.security_impact_scale["LOW"]
    )
    assert risk == round(expected, 2)


def test_matches_spec_example_change(example_graph, scoring_config):
    change = example_graph.get_node("CHG-3421")
    risk = compute_change_risk(example_graph, change, scoring_config)
    # Locked-in value for the spec §16 worked example (CHG-3421 against
    # CMP-TRANSFER, defect_count_12m=8, historical_failure_rate=0.18).
    assert risk == 49.16


def test_breaking_change_increases_risk(empty_graph, scoring_config):
    change = _change(breaking_change=False)
    empty_graph.add_node(change)
    baseline = compute_change_risk(empty_graph, change, scoring_config)

    breaking = _change(id="CHG-2", change_id="CHG-2", breaking_change=True)
    empty_graph.add_node(breaking)
    with_breaking = compute_change_risk(empty_graph, breaking, scoring_config)

    assert with_breaking > baseline
    assert with_breaking - baseline == round(
        scoring_config.change_risk_weights["breaking_change"] * 100, 2
    )


def test_higher_criticality_and_complexity_increase_risk(empty_graph, scoring_config):
    low = _change(business_criticality="LOW", technical_complexity_score=0)
    empty_graph.add_node(low)
    low_risk = compute_change_risk(empty_graph, low, scoring_config)

    high = _change(
        id="CHG-2",
        change_id="CHG-2",
        business_criticality="CRITICAL",
        technical_complexity_score=100,
    )
    empty_graph.add_node(high)
    high_risk = compute_change_risk(empty_graph, high, scoring_config)

    assert high_risk > low_risk
