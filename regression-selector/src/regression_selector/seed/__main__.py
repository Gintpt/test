"""Seed the configured graph with the spec §16 worked example.

    python -m regression_selector.seed

Writes into whichever graph the service itself would use: a real Neo4j
instance when `NEO4J_URI` is set, otherwise the in-memory graph (where it
is a no-op, since that backend seeds itself at startup and does not
survive the process). Run this once after starting Neo4j so
`POST /releases/REL-6.8.1/select` has something to traverse -- a fresh
Neo4j is empty and would otherwise 404.
"""

from __future__ import annotations

import os
import sys

from ..api.deps import get_graph_repository
from ..graph.memory_repository import MemoryGraphRepository
from .example_data import build_example_graph


def main() -> int:
    graph = get_graph_repository()

    if isinstance(graph, MemoryGraphRepository) and not os.environ.get("NEO4J_URI"):
        print(
            "NEO4J_URI is not set, so the service uses an in-memory graph that "
            "already seeds itself at startup and is discarded when the process "
            "exits. Nothing to do.\n"
            "Set NEO4J_URI (and NEO4J_USER/NEO4J_PASSWORD) to seed a real Neo4j.",
            file=sys.stderr,
        )
        return 0

    build_example_graph(graph)
    print("Seeded the spec §16 example graph (REL-6.8.1 / CHG-3421 / TC-101).")
    print("Try: curl -X POST localhost:8000/releases/REL-6.8.1/select")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
