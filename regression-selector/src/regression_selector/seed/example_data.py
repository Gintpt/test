"""Builds the MVP example graph from spec §16/§17/§20 into any
GraphRepository. Used by the demo API and the end-to-end tests -- it is
the same REL-6.8.1 / CHG-3421 / PAY-142-AC03 / TC-101 / BUG-144 scenario
worked through in the technical design spec.
"""

from __future__ import annotations

from ..domain.metadata import MetadataType, Provenance
from ..domain.models import (
    AcceptanceCriterion,
    ApiEndpoint,
    BusinessRule,
    Change,
    Component,
    Defect,
    Relationship,
    Release,
    TestCase,
)
from ..graph.repository import GraphRepository

API_NODE_ID = "API-POST-TRANSFERS"


def _observed(source: str) -> Provenance:
    return Provenance(metadata_type=MetadataType.OBSERVED, source=source)


def build_example_graph(graph: GraphRepository) -> None:
    graph.add_node(
        Release(id="REL-6.8.1", release_id="REL-6.8.1", baseline_version="6.8.0")
    )

    graph.add_node(
        Change(
            id="CHG-3421",
            change_id="CHG-3421",
            business_criticality="HIGH",
            files_changed=8,
            lines_changed=165,
            components_changed=2,
            technical_complexity_score=65,
            breaking_change=False,
            security_impact="MEDIUM",
            provenance={
                "business_criticality": _observed("Product catalog/Jira"),
                "files_changed": _observed("Git diff"),
                "lines_changed": _observed("Git diff"),
                "components_changed": _observed("Git mapping"),
                "technical_complexity_score": _observed("Change analyzer"),
                "breaking_change": _observed("OpenAPI/schema diff"),
                "security_impact": _observed("Security/change classification"),
            },
        )
    )

    graph.add_node(
        AcceptanceCriterion(
            id="PAY-142-AC03",
            ac_id="PAY-142-AC03",
            text="Reject transfer above limit",
            criticality="HIGH",
            provenance={"criticality": _observed("Requirement metadata")},
        )
    )

    graph.add_node(
        BusinessRule(
            id="BR-PAY-003",
            rule_id="BR-PAY-003",
            name="DailyTransferLimit",
            criticality="HIGH",
            provenance={"criticality": _observed("Business rules catalog")},
        )
    )

    graph.add_node(
        Component(
            id="CMP-TRANSFER",
            component_id="CMP-TRANSFER",
            criticality="CRITICAL",
            defect_count_12m=8,
            historical_failure_rate=0.18,
            provenance={
                "criticality": _observed("Application catalog"),
                "defect_count_12m": _observed("Defect analytics"),
                "historical_failure_rate": _observed("Test analytics"),
            },
        )
    )

    graph.add_node(
        ApiEndpoint(id=API_NODE_ID, method_path="POST /transfers")
    )

    graph.add_node(
        TestCase(
            id="TC-101",
            test_id="TC-101",
            business_criticality=90,
            product_failure_rate=0.15,
            defect_detection_score=85,
            escaped_defect_score=70,
            coverage_uniqueness_score=55,
            flakiness_rate=0.01,
            avg_duration_sec=30,
            mandatory_flag=False,
            provenance={
                "business_criticality": _observed("Covered AC/rule/component"),
                "product_failure_rate": _observed("Execution analytics"),
                "defect_detection_score": _observed("Defect analytics"),
                "escaped_defect_score": _observed("Incident/defect analytics"),
                "coverage_uniqueness_score": _observed("Knowledge Graph"),
                "flakiness_rate": _observed("Execution analytics"),
                "avg_duration_sec": _observed("Execution analytics"),
                "mandatory_flag": _observed("Test policy"),
            },
        )
    )

    graph.add_node(
        Defect(
            id="BUG-144",
            defect_id="BUG-144",
            severity="HIGH",
            production_escape=False,
            created_date="2026-04-01",
            provenance={
                "severity": _observed("Jira"),
                "production_escape": _observed("Defect system"),
                "created_date": _observed("Jira"),
            },
        )
    )

    edges = [
        ("REL-6.8.1", "CONTAINS_CHANGE", "CHG-3421", "CI/CD"),
        ("CHG-3421", "MODIFIES", "PAY-142-AC03", "Jira/ADO"),
        ("CHG-3421", "AFFECTS_RULE", "BR-PAY-003", "Requirement KB"),
        ("CHG-3421", "CHANGES_COMPONENT", "CMP-TRANSFER", "Git mapping"),
        ("CHG-3421", "CHANGES_API", API_NODE_ID, "OpenAPI diff"),
        ("TC-101", "VALIDATES", "PAY-142-AC03", "Test management"),
        ("TC-101", "VALIDATES_RULE", "BR-PAY-003", "Test management"),
        ("TC-101", "EXERCISES", "CMP-TRANSFER", "Test management"),
        ("TC-101", "CALLS_API", API_NODE_ID, "Test management"),
        ("BUG-144", "ROOT_CAUSED_BY", "CMP-TRANSFER", "Defect analytics"),
        ("BUG-144", "DETECTED_BY", "TC-101", "Defect analytics"),
    ]
    for from_id, rel_type, to_id, source in edges:
        graph.add_relationship(
            Relationship(
                from_id=from_id,
                type=rel_type,
                to_id=to_id,
                metadata_type=MetadataType.OBSERVED,
                source=source,
                relationship_strength=1.0,
            )
        )
