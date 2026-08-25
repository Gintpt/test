from __future__ import annotations

import pytest

from regression_selector.graph.memory_repository import MemoryGraphRepository
from regression_selector.scoring.config import load_scoring_config
from regression_selector.seed.example_data import build_example_graph


@pytest.fixture
def scoring_config():
    return load_scoring_config()


@pytest.fixture
def empty_graph():
    return MemoryGraphRepository()


@pytest.fixture
def example_graph():
    """The spec §16 worked example graph: REL-6.8.1 / CHG-3421 /
    PAY-142-AC03 / BR-PAY-003 / CMP-TRANSFER / TC-101 / BUG-144."""
    repo = MemoryGraphRepository()
    build_example_graph(repo)
    return repo
