"""Knowledge Graph node, relationship, candidate and score domain models.

Node fields mirror spec §4 (node list) and §5 (node metadata design).
Relationship fields mirror spec §6 (relationship design) and §7
(relationship metadata).
"""

from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, Field, model_validator

from .metadata import MetadataType, Provenance


class GraphNode(BaseModel):
    """Base class for every Knowledge Graph node type.

    `provenance` must cover every field name in `SCORING_FIELDS` for the
    concrete subclass -- this is what makes "every scoring-relevant field
    has a source and metadata type" (spec §22) a structural guarantee
    rather than a convention.
    """

    SCORING_FIELDS: ClassVar[frozenset[str]] = frozenset()

    id: str
    provenance: dict[str, Provenance] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _scoring_fields_have_provenance(self) -> GraphNode:
        missing = self.SCORING_FIELDS - self.provenance.keys()
        if missing:
            raise ValueError(
                f"{type(self).__name__} {self.id!r} is missing provenance for "
                f"scoring-relevant field(s): {sorted(missing)} (spec §22)"
            )
        return self

    @property
    def label(self) -> str:
        return type(self).__name__


class Release(GraphNode):
    SCORING_FIELDS: ClassVar[frozenset[str]] = frozenset()
    release_id: str
    baseline_version: str


class Change(GraphNode):
    SCORING_FIELDS: ClassVar[frozenset[str]] = frozenset(
        {
            "business_criticality",
            "files_changed",
            "lines_changed",
            "components_changed",
            "technical_complexity_score",
            "breaking_change",
            "security_impact",
        }
    )
    change_id: str
    business_criticality: str  # LOW/MEDIUM/HIGH/CRITICAL
    files_changed: int
    lines_changed: int
    components_changed: int
    technical_complexity_score: float  # already 0-100
    breaking_change: bool
    security_impact: str  # LOW/MEDIUM/HIGH


class AcceptanceCriterion(GraphNode):
    SCORING_FIELDS: ClassVar[frozenset[str]] = frozenset({"criticality"})
    ac_id: str
    text: str
    criticality: str


class BusinessRule(GraphNode):
    SCORING_FIELDS: ClassVar[frozenset[str]] = frozenset({"criticality"})
    rule_id: str
    name: str = ""
    criticality: str


class Component(GraphNode):
    SCORING_FIELDS: ClassVar[frozenset[str]] = frozenset(
        {"criticality", "defect_count_12m", "historical_failure_rate"}
    )
    component_id: str
    criticality: str
    defect_count_12m: int
    historical_failure_rate: float  # 0-1


class ApiEndpoint(GraphNode):
    """`API` node type (renamed to avoid shadowing the Python builtin/keyword-ish name)."""

    SCORING_FIELDS: ClassVar[frozenset[str]] = frozenset()
    method_path: str


class TestCase(GraphNode):
    # Not a pytest test class -- this is the spec's `TestCase` node type.
    __test__: ClassVar[bool] = False

    SCORING_FIELDS: ClassVar[frozenset[str]] = frozenset(
        {
            "business_criticality",
            "product_failure_rate",
            "defect_detection_score",
            "escaped_defect_score",
            "coverage_uniqueness_score",
            "flakiness_rate",
            "avg_duration_sec",
            "mandatory_flag",
        }
    )
    test_id: str
    business_criticality: float  # 0-100, derived from covered AC/rule/component
    product_failure_rate: float  # 0-1
    defect_detection_score: float  # 0-100
    escaped_defect_score: float  # 0-100
    coverage_uniqueness_score: float  # 0-100
    flakiness_rate: float  # 0-1
    avg_duration_sec: float
    mandatory_flag: bool = False


class Defect(GraphNode):
    SCORING_FIELDS: ClassVar[frozenset[str]] = frozenset(
        {"severity", "production_escape", "created_date"}
    )
    defect_id: str
    severity: str
    production_escape: bool
    created_date: str


NODE_TYPES: dict[str, type[GraphNode]] = {
    cls.__name__: cls
    for cls in (
        Release,
        Change,
        AcceptanceCriterion,
        BusinessRule,
        Component,
        ApiEndpoint,
        TestCase,
        Defect,
    )
}


class RelationshipType(str):
    """String constants for the edge types defined in spec §6."""

    CONTAINS_CHANGE = "CONTAINS_CHANGE"
    MODIFIES = "MODIFIES"
    AFFECTS_RULE = "AFFECTS_RULE"
    CHANGES_COMPONENT = "CHANGES_COMPONENT"
    CHANGES_API = "CHANGES_API"
    REFERENCES_RULE = "REFERENCES_RULE"
    DEPENDS_ON = "DEPENDS_ON"
    VALIDATES = "VALIDATES"
    VALIDATES_RULE = "VALIDATES_RULE"
    EXERCISES = "EXERCISES"
    CALLS_API = "CALLS_API"
    ROOT_CAUSED_BY = "ROOT_CAUSED_BY"
    DETECTED_BY = "DETECTED_BY"


class Relationship(BaseModel):
    """A directed edge between two nodes, carrying spec §7 metadata."""

    from_id: str
    type: str
    to_id: str
    metadata_type: MetadataType
    source: str
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    relationship_strength: float = Field(default=1.0, ge=0.0, le=1.0)
    evidence: str | None = None
    active: bool = True
    last_verified_at: str | None = None

    @model_validator(mode="after")
    def _ai_inferred_requires_confidence_and_evidence(self) -> Relationship:
        if self.metadata_type is MetadataType.AI_INFERRED:
            if self.confidence is None:
                raise ValueError(
                    "AI-inferred relationship must carry a confidence value (spec §8/§22)"
                )
            if not self.evidence:
                raise ValueError(
                    "AI-inferred relationship must carry evidence (spec §8/§22)"
                )
        return self


class EvidencePath(BaseModel):
    """One traversal path found for a single Impact Relevance channel."""

    channel: str  # requirement | technical | historical | dependency | semantic
    node_ids: list[str]
    relationship_types: list[str]
    strength: float  # 0-1, product of edge relationship_strength along the path
    confidence: float  # 0-1, path-confidence per spec §14
    metadata_types: list[MetadataType]

    def describe(self) -> str:
        return " -> ".join(self.node_ids)


class ScoreBreakdown(BaseModel):
    """Sub-scores that feed the Final Score (spec §10)."""

    impact_relevance: float
    change_risk: float
    test_risk: float
    candidate_confidence: float
    penalty: float


class Candidate(BaseModel):
    """A single merged Change + TestCase regression candidate (spec §9)."""

    release_id: str
    change_id: str
    test_id: str
    impact_paths: list[EvidencePath]

    @property
    def candidate_id(self) -> str:
        return f"{self.release_id}|{self.change_id}|{self.test_id}"

    @property
    def evidence_channels(self) -> list[str]:
        # order-stable, de-duplicated
        seen: list[str] = []
        for path in self.impact_paths:
            if path.channel not in seen:
                seen.append(path.channel)
        return seen

    @property
    def strongest_evidence(self) -> str | None:
        if not self.impact_paths:
            return None
        best = max(self.impact_paths, key=lambda p: p.confidence)
        return best.describe()


class ScoreResult(BaseModel):
    """Persisted, reproducible result for one Candidate (spec §20)."""

    release_id: str
    change_id: str
    test_id: str
    model_version: str
    impact_relevance: float
    change_risk: float
    test_risk: float
    candidate_confidence: float
    penalty: float
    final_score: float
    decision: str
    priority: str
    strongest_evidence: str | None
    evidence_channels: list[str]
    computed_at: str
