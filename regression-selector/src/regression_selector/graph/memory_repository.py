"""In-memory GraphRepository implementation.

Used for unit/integration tests and for local demos so the pipeline can run
with zero external infrastructure. Same interface as
`Neo4jGraphRepository`, so tests exercise real scoring/candidate logic
without needing a live Neo4j server.
"""

from __future__ import annotations

from collections import defaultdict

from ..domain.models import Change, GraphNode, Relationship, Release, TestCase
from .repository import GraphRepository


class MemoryGraphRepository(GraphRepository):
    def __init__(self) -> None:
        self._nodes: dict[str, GraphNode] = {}
        self._outgoing: dict[str, list[Relationship]] = defaultdict(list)
        self._incoming: dict[str, list[Relationship]] = defaultdict(list)

    def add_node(self, node: GraphNode) -> None:
        self._nodes[node.id] = node

    def add_relationship(self, relationship: Relationship) -> None:
        if relationship.from_id not in self._nodes:
            raise KeyError(f"unknown node id: {relationship.from_id!r}")
        if relationship.to_id not in self._nodes:
            raise KeyError(f"unknown node id: {relationship.to_id!r}")
        self._outgoing[relationship.from_id].append(relationship)
        self._incoming[relationship.to_id].append(relationship)

    def get_node(self, node_id: str) -> GraphNode | None:
        return self._nodes.get(node_id)

    def outgoing(
        self, node_id: str, rel_type: str | None = None
    ) -> list[Relationship]:
        rels = self._outgoing.get(node_id, [])
        return [
            r for r in rels if r.active and (rel_type is None or r.type == rel_type)
        ]

    def incoming(
        self, node_id: str, rel_type: str | None = None
    ) -> list[Relationship]:
        rels = self._incoming.get(node_id, [])
        return [
            r for r in rels if r.active and (rel_type is None or r.type == rel_type)
        ]

    def changes_in_release(self, release_id: str) -> list[Change]:
        changes = []
        for rel in self.outgoing(release_id, "CONTAINS_CHANGE"):
            node = self.get_node(rel.to_id)
            if isinstance(node, Change):
                changes.append(node)
        return changes

    def get_test_case(self, test_id: str) -> TestCase | None:
        node = self.get_node(test_id)
        return node if isinstance(node, TestCase) else None

    def get_release(self, release_id: str) -> Release | None:
        node = self.get_node(release_id)
        return node if isinstance(node, Release) else None
