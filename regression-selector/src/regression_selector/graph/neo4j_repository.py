"""Neo4j-backed GraphRepository implementation.

Nodes are stored with a label equal to their Python class name (e.g.
`:Change`, `:TestCase`) and `id` as the MERGE key. Relationships use the
edge type from spec §6 directly as the Cypher relationship type (e.g.
`:MODIFIES`, `:VALIDATES`).

`provenance` (a dict of field-name -> Provenance) has no natural property
representation in Neo4j (property values must be primitives or arrays of
primitives), so it is stored as a JSON string under `_provenance_json` and
rehydrated on read.
"""

from __future__ import annotations

import json
from typing import Any

from neo4j import Driver

from ..domain.metadata import Provenance
from ..domain.models import NODE_TYPES, Change, GraphNode, Relationship, Release, TestCase
from .repository import GraphRepository


def _node_to_properties(node: GraphNode) -> dict[str, Any]:
    props = node.model_dump(exclude={"provenance"})
    props["_provenance_json"] = json.dumps(
        {k: v.model_dump(mode="json") for k, v in node.provenance.items()}
    )
    return props


def _properties_to_node(label: str, props: dict[str, Any]) -> GraphNode:
    node_cls = NODE_TYPES.get(label)
    if node_cls is None:
        raise ValueError(f"unknown node label: {label!r}")
    props = dict(props)
    provenance_json = props.pop("_provenance_json", "{}")
    provenance = {
        k: Provenance.model_validate(v) for k, v in json.loads(provenance_json).items()
    }
    return node_cls.model_validate({**props, "provenance": provenance})


def _relationship_to_properties(rel: Relationship) -> dict[str, Any]:
    return rel.model_dump(exclude={"from_id", "to_id", "type"}, mode="json")


def _properties_to_relationship(
    from_id: str, rel_type: str, to_id: str, props: dict[str, Any]
) -> Relationship:
    return Relationship.model_validate(
        {**props, "from_id": from_id, "to_id": to_id, "type": rel_type}
    )


class Neo4jGraphRepository(GraphRepository):
    def __init__(self, driver: Driver, database: str | None = None) -> None:
        self._driver = driver
        self._database = database

    def _session(self):
        return self._driver.session(database=self._database)

    def add_node(self, node: GraphNode) -> None:
        label = node.label
        props = _node_to_properties(node)
        with self._session() as session:
            session.run(
                f"MERGE (n:{label} {{id: $id}}) SET n += $props",
                id=node.id,
                props=props,
            )

    def add_relationship(self, relationship: Relationship) -> None:
        props = _relationship_to_properties(relationship)
        with self._session() as session:
            session.run(
                f"""
                MATCH (a {{id: $from_id}}), (b {{id: $to_id}})
                MERGE (a)-[r:{relationship.type}]->(b)
                SET r += $props
                """,
                from_id=relationship.from_id,
                to_id=relationship.to_id,
                props=props,
            )

    def get_node(self, node_id: str) -> GraphNode | None:
        with self._session() as session:
            record = session.run(
                "MATCH (n {id: $id}) RETURN labels(n) AS labels, n AS props",
                id=node_id,
            ).single()
        if record is None:
            return None
        labels = [label for label in record["labels"] if label in NODE_TYPES]
        if not labels:
            return None
        return _properties_to_node(labels[0], dict(record["props"]))

    def outgoing(
        self, node_id: str, rel_type: str | None = None
    ) -> list[Relationship]:
        rel_clause = f":{rel_type}" if rel_type else ""
        with self._session() as session:
            records = session.run(
                f"""
                MATCH (a {{id: $id}})-[r{rel_clause}]->(b)
                WHERE coalesce(r.active, true) = true
                RETURN type(r) AS rtype, b.id AS to_id, r AS props
                """,
                id=node_id,
            )
            return [
                _properties_to_relationship(node_id, rec["rtype"], rec["to_id"], dict(rec["props"]))
                for rec in records
            ]

    def incoming(
        self, node_id: str, rel_type: str | None = None
    ) -> list[Relationship]:
        rel_clause = f":{rel_type}" if rel_type else ""
        with self._session() as session:
            records = session.run(
                f"""
                MATCH (a)-[r{rel_clause}]->(b {{id: $id}})
                WHERE coalesce(r.active, true) = true
                RETURN type(r) AS rtype, a.id AS from_id, r AS props
                """,
                id=node_id,
            )
            return [
                _properties_to_relationship(
                    rec["from_id"], rec["rtype"], node_id, dict(rec["props"])
                )
                for rec in records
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

    def ensure_constraints(self) -> None:
        """Create uniqueness constraints on `id` for every known node label.

        Safe to call repeatedly (`IF NOT EXISTS`); call once at startup.
        """
        with self._session() as session:
            for label in NODE_TYPES:
                session.run(
                    f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.id IS UNIQUE"
                )
