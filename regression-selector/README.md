# Regression Test Candidate Selection (MVP)

An AI-assisted regression test selection engine, implementing the
"Regression Test Candidate Selection -- MVP" technical design spec:
a Knowledge Graph of releases/changes/requirements/components/tests,
explainable multi-factor scoring, and deterministic, reproducible
Final Scores with a policy layer for mandatory-test overrides.

This is a separate Python service living alongside this repo's Playwright
E2E suite (which remains at the repo root, untouched). It is not a UI test
runner -- it decides *which* regression tests are worth running for a given
release change, and exposes that decision (with its evidence) over a REST
API.

## Stack

- **Python 3.11+ / FastAPI** -- REST API service (`uvicorn`).
- **Neo4j** -- Knowledge Graph store for nodes/relationships (spec §3, §21).
  An in-memory graph (`MemoryGraphRepository`) implements the same
  interface and is used automatically when `NEO4J_URI` is unset, so the
  service and its tests run with zero external infrastructure.
- **SQLite** -- append-only store for scoring results/evidence (spec's
  "relational/analytical store", §3, §21).

## Layout

```
config/scoring.yaml       weights, normalization bands, penalty tables, thresholds
src/regression_selector/
  domain/                 Node, Relationship, Candidate, ScoreResult models + provenance rules
  graph/                  GraphRepository interface + Neo4j / in-memory implementations
  candidates/             graph traversal (impact-evidence paths) + candidate merging
  scoring/                Impact Relevance, Change Risk, Test Risk, Confidence, Penalties, Final Score, Policy
  pipeline/                orchestrates the end-to-end sequence (spec §19)
  persistence/             SQLite result store
  seed/                    the spec §16 worked example, for demos/tests
  api/                     FastAPI routes
  main.py                  FastAPI app
tests/                     unit tests per scoring module + end-to-end pipeline/API tests
```

## Setup

```bash
cd regression-selector
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Run the API

Without Neo4j (in-memory graph, seeded with the spec's worked example):

```bash
uvicorn regression_selector.main:app --reload
```

With Neo4j:

```bash
docker compose up -d neo4j
export NEO4J_URI=bolt://localhost:7687
export NEO4J_USER=neo4j
export NEO4J_PASSWORD=regression-selector-dev
uvicorn regression_selector.main:app --reload
```

Then:

```bash
curl -X POST localhost:8000/releases/REL-6.8.1/select | jq
```

reproduces the spec §17/§20 worked example (Final Score 79.0, RECOMMENDED/P2
for CHG-3421 + TC-101).

## Tests

```bash
pytest
```

Tests run entirely against `MemoryGraphRepository` -- no Neo4j server
required. Test files map closely to the spec's own sections so the
traceability runs both ways:

| Spec section | Test file |
|---|---|
| §10 Final scoring model | `test_final_score.py` |
| §11 Impact Relevance | `test_impact_relevance.py` |
| §12 Change Risk | `test_change_risk.py` |
| §13 Test Risk | `test_test_risk.py` |
| §14 Candidate Confidence | `test_confidence.py` |
| §15 Penalties | `test_penalties.py` |
| §18 Selection thresholds | `test_policy.py` |
| §9 Candidate generation / merging | `test_aggregator.py` |
| §8, §22 metadata provenance rules | `test_metadata_validation.py` |
| §16/§17/§19/§20 end-to-end example | `test_pipeline_end_to_end.py` |
| §22 acceptance criteria | `test_acceptance_criteria.py` |
| REST surface | `test_api.py` |

## Lint

```bash
ruff check .
```

## Out of scope for this MVP (spec §23)

Function/line-level graph modeling, full TestRun/TestResult graph nodes,
autonomous test generation, agentic suite optimization, complex
probabilistic graphical models, automatic self-healing.
