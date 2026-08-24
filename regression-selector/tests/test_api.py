"""REST surface smoke tests. Uses FastAPI dependency_overrides so the app
under test always runs against a fresh in-memory graph + temp SQLite store,
never a real Neo4j/production database."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from regression_selector.api.deps import (
    get_graph_repository,
    get_result_store,
    get_scoring_config,
)
from regression_selector.graph.memory_repository import MemoryGraphRepository
from regression_selector.main import app
from regression_selector.persistence.sqlite_store import ResultStore
from regression_selector.scoring.config import load_scoring_config
from regression_selector.seed.example_data import build_example_graph


@pytest.fixture
def client(tmp_path):
    graph = MemoryGraphRepository()
    build_example_graph(graph)
    store = ResultStore(tmp_path / "api-results.db")
    config = load_scoring_config()

    app.dependency_overrides[get_graph_repository] = lambda: graph
    app.dependency_overrides[get_result_store] = lambda: store
    app.dependency_overrides[get_scoring_config] = lambda: config
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        store.close()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_select_candidates_for_known_release(client):
    response = client.post("/releases/REL-6.8.1/select")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["change_id"] == "CHG-3421"
    assert body[0]["test_id"] == "TC-101"
    assert body[0]["decision"] == "RECOMMENDED"


def test_select_candidates_for_unknown_release_is_404(client):
    response = client.post("/releases/REL-DOES-NOT-EXIST/select")
    assert response.status_code == 404


def test_list_and_get_candidate_after_selection(client):
    client.post("/releases/REL-6.8.1/select")

    listed = client.get("/releases/REL-6.8.1/candidates")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    fetched = client.get("/candidates/REL-6.8.1/CHG-3421/TC-101")
    assert fetched.status_code == 200
    assert fetched.json()["final_score"] == listed.json()[0]["final_score"]


def test_get_candidate_before_selection_is_404(client):
    response = client.get("/candidates/REL-6.8.1/CHG-3421/TC-101")
    assert response.status_code == 404
