"""Change Risk (spec §12). Calculated once per Change and cached by
change_id -- the caching itself lives in the pipeline layer; this module is
a pure function of (graph, change, config) so it stays trivially testable.
"""

from __future__ import annotations

from ..domain.models import Change, Component
from ..graph.repository import GraphRepository
from .config import ScoringConfig


def _normalize(value: float, ceiling: float) -> float:
    if ceiling <= 0:
        return 0.0
    return max(0.0, min(1.0, value / ceiling)) * 100


def _change_magnitude(change: Change, config: ScoringConfig) -> float:
    bands = config.change_magnitude_bands
    scores = [
        _normalize(change.files_changed, bands.files_changed_ceiling),
        _normalize(change.lines_changed, bands.lines_changed_ceiling),
        _normalize(change.components_changed, bands.components_changed_ceiling),
    ]
    return sum(scores) / len(scores)


def _changed_components(graph: GraphRepository, change: Change) -> list[Component]:
    components = []
    for rel in graph.outgoing(change.id, "CHANGES_COMPONENT"):
        node = graph.get_node(rel.to_id)
        if isinstance(node, Component):
            components.append(node)
    return components


def _dependency_risk(
    graph: GraphRepository, components: list[Component], config: ScoringConfig
) -> float:
    downstream: set[str] = set()
    for component in components:
        for rel in graph.outgoing(component.id, "DEPENDS_ON"):
            downstream.add(rel.to_id)
    return _normalize(len(downstream), config.dependency_risk_bands.components_ceiling)


def _historical_defect_risk(
    components: list[Component], config: ScoringConfig
) -> float:
    if not components:
        return 0.0
    bands = config.historical_defect_risk_bands
    per_component_scores = []
    for component in components:
        count_score = _normalize(
            component.defect_count_12m, bands.defect_count_12m_ceiling
        )
        rate_score = _normalize(
            component.historical_failure_rate, bands.historical_failure_rate_ceiling
        )
        per_component_scores.append(
            bands.defect_count_weight * count_score
            + bands.failure_rate_weight * rate_score
        )
    return sum(per_component_scores) / len(per_component_scores)


def compute_change_risk(
    graph: GraphRepository, change: Change, config: ScoringConfig
) -> float:
    weights = config.change_risk_weights
    components = _changed_components(graph, change)

    business = config.criticality_scale[change.business_criticality]
    magnitude = _change_magnitude(change, config)
    technical_complexity = change.technical_complexity_score
    dependency = _dependency_risk(graph, components, config)
    historical = _historical_defect_risk(components, config)
    security = config.security_impact_scale[change.security_impact]
    breaking = 100.0 if change.breaking_change else 0.0

    total = (
        weights["business_criticality"] * business
        + weights["change_magnitude"] * magnitude
        + weights["technical_complexity"] * technical_complexity
        + weights["dependency_risk"] * dependency
        + weights["historical_defect_risk"] * historical
        + weights["financial_security_impact"] * security
        + weights["breaking_change"] * breaking
    )
    return round(total, 2)
