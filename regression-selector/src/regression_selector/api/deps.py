"""FastAPI dependency providers.

Graph backend selection: if `NEO4J_URI` is set, the API talks to a real
Neo4j instance (spec's recommended production graph store, §21). With no
`NEO4J_URI`, it falls back to an in-memory graph seeded with the spec's
worked example (§16), so the service is runnable with zero external
infrastructure for local dev/demo -- the same `GraphRepository` interface
either way, so route/scoring code never branches on which backend is live.
"""

from __future__ import annotations

import os
from functools import lru_cache

from ..graph.memory_repository import MemoryGraphRepository
from ..graph.repository import GraphRepository
from ..persistence.sqlite_store import ResultStore
from ..scoring.config import ScoringConfig, load_scoring_config


@lru_cache
def get_scoring_config() -> ScoringConfig:
    return load_scoring_config(os.environ.get("SCORING_CONFIG_PATH"))


@lru_cache
def get_graph_repository() -> GraphRepository:
    uri = os.environ.get("NEO4J_URI")
    if uri:
        from neo4j import GraphDatabase, NotificationMinimumSeverity

        from ..graph.neo4j_repository import Neo4jGraphRepository

        driver = GraphDatabase.driver(
            uri,
            auth=(
                os.environ.get("NEO4J_USER", "neo4j"),
                os.environ.get("NEO4J_PASSWORD", ""),
            ),
            # Candidate generation probes every channel's relationship type,
            # so a graph that legitimately has no DEPENDS_ON or
            # AI_SEMANTIC_LINK edges yet makes Neo4j emit an
            # "unknown relationship type" warning per request. The empty
            # result is the correct answer for that channel, so silence the
            # notification rather than log noise that reads like a fault.
            notifications_min_severity=NotificationMinimumSeverity.OFF,
        )
        repo = Neo4jGraphRepository(driver, database=os.environ.get("NEO4J_DATABASE"))
        repo.ensure_constraints()
        return repo

    from ..seed.example_data import build_example_graph

    repo = MemoryGraphRepository()
    build_example_graph(repo)
    return repo


@lru_cache
def get_result_store() -> ResultStore:
    return ResultStore(os.environ.get("SQLITE_PATH", "regression_selector.db"))
