"""Graph repository interface.

The scoring/candidate-generation code depends only on this interface, never
on Neo4j or the in-memory implementation directly. That is what lets the
MVP run against `MemoryGraphRepository` in tests/CI (no external infra) and
`Neo4jGraphRepository` in real deployments, per spec §21 ("Use a graph
database for entities/relationships...").
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..domain.models import Change, GraphNode, Relationship, Release, TestCase


class GraphRepository(ABC):
    # -- writes --------------------------------------------------------
    @abstractmethod
    def add_node(self, node: GraphNode) -> None: ...

    @abstractmethod
    def add_relationship(self, relationship: Relationship) -> None: ...

    # -- reads -----------------------------------------------------------
    @abstractmethod
    def get_node(self, node_id: str) -> GraphNode | None: ...

    @abstractmethod
    def outgoing(
        self, node_id: str, rel_type: str | None = None
    ) -> list[Relationship]:
        """Relationships where `node_id` is the source, active only."""

    @abstractmethod
    def incoming(
        self, node_id: str, rel_type: str | None = None
    ) -> list[Relationship]:
        """Relationships where `node_id` is the target, active only."""

    @abstractmethod
    def changes_in_release(self, release_id: str) -> list[Change]:
        """Changes reached via Release -CONTAINS_CHANGE-> Change."""

    @abstractmethod
    def get_test_case(self, test_id: str) -> TestCase | None: ...

    @abstractmethod
    def get_release(self, release_id: str) -> Release | None: ...
