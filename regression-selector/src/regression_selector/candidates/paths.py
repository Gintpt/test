"""Traverse the Knowledge Graph to find impact-evidence paths for a Change.

One function per Impact Relevance channel (spec §11). Each returns every
valid path it finds from `Change` to a `TestCase`; the aggregator merges
paths for the same (change, test) pair into one Candidate, and the scoring
layer later picks the strongest path per channel.

Channel -> traversal (spec §11 "Example evidence" column):
  requirement  Change -> AC <- Test              (and AC -> BusinessRule <- Test)
  technical    Change -> Component/API <- Test
  historical   Change/Component <-> Defect <-> Test
  dependency   Change -> Component -> Component <- Test
  semantic     AI semantic relationship (direct AI-inferred Change<->Test link)
"""

from __future__ import annotations

from ..domain.models import Change, EvidencePath, Relationship
from ..graph.repository import GraphRepository
from ..scoring.confidence import path_confidence
from ..scoring.config import ScoringConfig

# Edge type used for direct AI-inferred Change<->TestCase semantic evidence.
# Not one of the core spec §6 relationships (which are all Observed/Derived
# traceability); modeled as a single extra edge type rather than a new node
# type, per spec §21 ("do not add deeper graph entities in MVP").
AI_SEMANTIC_LINK = "AI_SEMANTIC_LINK"


def _path(
    channel: str,
    node_ids: list[str],
    relationships: list[Relationship],
    config: ScoringConfig,
) -> EvidencePath:
    strength = 1.0
    for rel in relationships:
        strength *= rel.relationship_strength
    return EvidencePath(
        channel=channel,
        node_ids=node_ids,
        relationship_types=[r.type for r in relationships],
        strength=round(strength, 4),
        confidence=round(path_confidence(relationships, config), 4),
        metadata_types=[r.metadata_type for r in relationships],
    )


def find_requirement_paths(
    graph: GraphRepository, change: Change, config: ScoringConfig
) -> list[EvidencePath]:
    paths: list[EvidencePath] = []

    # Change -> AC <- Test
    for modifies in graph.outgoing(change.id, "MODIFIES"):
        ac_id = modifies.to_id
        for validates in graph.incoming(ac_id, "VALIDATES"):
            test_id = validates.from_id
            paths.append(
                _path(
                    "requirement",
                    [change.id, ac_id, test_id],
                    [modifies, validates],
                    config,
                )
            )
        # Change -> AC -> BusinessRule <- Test
        for references in graph.outgoing(ac_id, "REFERENCES_RULE"):
            rule_id = references.to_id
            for validates_rule in graph.incoming(rule_id, "VALIDATES_RULE"):
                test_id = validates_rule.from_id
                paths.append(
                    _path(
                        "requirement",
                        [change.id, ac_id, rule_id, test_id],
                        [modifies, references, validates_rule],
                        config,
                    )
                )

    # Change -> BusinessRule <- Test
    for affects in graph.outgoing(change.id, "AFFECTS_RULE"):
        rule_id = affects.to_id
        for validates_rule in graph.incoming(rule_id, "VALIDATES_RULE"):
            test_id = validates_rule.from_id
            paths.append(
                _path(
                    "requirement",
                    [change.id, rule_id, test_id],
                    [affects, validates_rule],
                    config,
                )
            )
    return paths


def find_technical_paths(
    graph: GraphRepository, change: Change, config: ScoringConfig
) -> list[EvidencePath]:
    paths: list[EvidencePath] = []

    # Change -> Component <- Test
    for changes_component in graph.outgoing(change.id, "CHANGES_COMPONENT"):
        component_id = changes_component.to_id
        for exercises in graph.incoming(component_id, "EXERCISES"):
            test_id = exercises.from_id
            paths.append(
                _path(
                    "technical",
                    [change.id, component_id, test_id],
                    [changes_component, exercises],
                    config,
                )
            )

    # Change -> API <- Test
    for changes_api in graph.outgoing(change.id, "CHANGES_API"):
        api_id = changes_api.to_id
        for calls_api in graph.incoming(api_id, "CALLS_API"):
            test_id = calls_api.from_id
            paths.append(
                _path(
                    "technical",
                    [change.id, api_id, test_id],
                    [changes_api, calls_api],
                    config,
                )
            )
    return paths


def find_historical_paths(
    graph: GraphRepository, change: Change, config: ScoringConfig
) -> list[EvidencePath]:
    paths: list[EvidencePath] = []
    for changes_component in graph.outgoing(change.id, "CHANGES_COMPONENT"):
        component_id = changes_component.to_id
        for root_caused in graph.incoming(component_id, "ROOT_CAUSED_BY"):
            defect_id = root_caused.from_id
            for detected_by in graph.outgoing(defect_id, "DETECTED_BY"):
                test_id = detected_by.to_id
                paths.append(
                    _path(
                        "historical",
                        [change.id, component_id, defect_id, test_id],
                        [changes_component, root_caused, detected_by],
                        config,
                    )
                )
    return paths


def find_dependency_paths(
    graph: GraphRepository, change: Change, config: ScoringConfig
) -> list[EvidencePath]:
    paths: list[EvidencePath] = []
    for changes_component in graph.outgoing(change.id, "CHANGES_COMPONENT"):
        component_id = changes_component.to_id
        for depends_on in graph.outgoing(component_id, "DEPENDS_ON"):
            downstream_id = depends_on.to_id
            for exercises in graph.incoming(downstream_id, "EXERCISES"):
                test_id = exercises.from_id
                paths.append(
                    _path(
                        "dependency",
                        [change.id, component_id, downstream_id, test_id],
                        [changes_component, depends_on, exercises],
                        config,
                    )
                )
    return paths


def find_semantic_paths(
    graph: GraphRepository, change: Change, config: ScoringConfig
) -> list[EvidencePath]:
    paths: list[EvidencePath] = []
    for link in graph.outgoing(change.id, AI_SEMANTIC_LINK):
        test_id = link.to_id
        paths.append(
            _path("semantic", [change.id, test_id], [link], config)
        )
    return paths


CHANNEL_FINDERS = {
    "requirement": find_requirement_paths,
    "technical": find_technical_paths,
    "historical": find_historical_paths,
    "dependency": find_dependency_paths,
    "semantic": find_semantic_paths,
}


def find_all_paths(
    graph: GraphRepository, change: Change, config: ScoringConfig
) -> list[EvidencePath]:
    all_paths: list[EvidencePath] = []
    for finder in CHANNEL_FINDERS.values():
        all_paths.extend(finder(graph, change, config))
    return all_paths
