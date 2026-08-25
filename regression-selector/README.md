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
src/regression_selector/
  config/scoring.yaml     weights, normalization bands, penalty tables, thresholds
                          (packaged, so it resolves in any install layout)
  domain/                 Node, Relationship, Candidate, ScoreResult models + provenance rules
  graph/                  GraphRepository interface + Neo4j / in-memory implementations
  candidates/             graph traversal (impact-evidence paths) + candidate merging
  scoring/                Impact Relevance, Change Risk, Test Risk, Confidence, Penalties, Final Score, Policy
  pipeline/               orchestrates the end-to-end sequence (spec §19)
  persistence/            SQLite result store
  seed/                   the spec §16 worked example (also `python -m
                          regression_selector.seed` to load it into Neo4j)
  api/                    FastAPI routes
  main.py                 FastAPI app
tests/                    unit tests per scoring module + end-to-end pipeline/API tests
```

## Deploying locally

Everything below is free and open source. Nothing here requires a
subscription, a licence key, or an account on any website — see
[Licensing](#licensing).

### Option A — no Neo4j (fastest, ~2 minutes)

The service falls back to an in-memory graph seeded with the spec's worked
example, so it runs with Python alone. Good for trying the scoring engine
and reading the API docs.

```bash
cd regression-selector
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn regression_selector.main:app --reload
```

```bash
curl -X POST localhost:8000/releases/REL-6.8.1/select | jq
```

Interactive API docs (Swagger UI): <http://localhost:8000/docs>

The in-memory graph is rebuilt at startup and discarded on exit — it holds
no data you ingest across restarts. Use Option B for anything real.

### Option B — full stack with Neo4j (Docker)

```bash
cd regression-selector
docker compose up -d --build          # starts Neo4j + the API
```

A fresh Neo4j is **empty**, so seed the example graph once (otherwise
`/releases/REL-6.8.1/select` correctly returns 404):

```bash
docker compose exec api python -m regression_selector.seed
curl -X POST localhost:8000/releases/REL-6.8.1/select | jq
```

Neo4j's own browser UI is at <http://localhost:7474> (user `neo4j`,
password `regression-selector-dev` — change it in `docker-compose.yml`
before using this anywhere but localhost).

To run only Neo4j in Docker and the API on the host (nicer for
development, gives you `--reload`):

```bash
docker compose up -d neo4j
export NEO4J_URI=bolt://localhost:7687
export NEO4J_USER=neo4j
export NEO4J_PASSWORD=regression-selector-dev
python -m regression_selector.seed
uvicorn regression_selector.main:app --reload
```

### Option C — Neo4j without Docker

Install Neo4j Community Edition natively, then use the same environment
variables as Option B:

- macOS: `brew install neo4j && neo4j start`
- Debian/Ubuntu: follow <https://neo4j.com/docs/operations-manual/current/installation/linux/debian/>
- Any OS: download the Community tarball/installer from
  <https://neo4j.com/deployment-center/> (no account needed for Community)

Set the initial password once with
`neo4j-admin dbms set-initial-password <password>`.

### Expected result

All options return the same scored candidate for the seeded example —
verified against both the in-memory graph and a real Neo4j 5:

```json
{ "change_id": "CHG-3421", "test_id": "TC-101",
  "impact_relevance": 85.0, "change_risk": 49.16, "test_risk": 59.75,
  "candidate_confidence": 95.0, "penalty": 0.0,
  "final_score": 70.2, "decision": "RECOMMENDED", "priority": "P2" }
```

70.2 lands in the same 70–84 "Recommended" band as the spec's §17 worked
example. The spec's own 79.0 comes from illustrative sub-scores (82/71/76/97)
rather than from the §16 graph's field values; this engine derives all four
sub-scores from the graph, so the exact number differs while the decision
matches.

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `NEO4J_URI` | *(unset → in-memory graph)* | e.g. `bolt://localhost:7687` |
| `NEO4J_USER` | `neo4j` | Neo4j username |
| `NEO4J_PASSWORD` | *(empty)* | Neo4j password |
| `NEO4J_DATABASE` | *(unset)* | Leave unset on Community (single DB) |
| `SQLITE_PATH` | `regression_selector.db` | Result-store file |
| `SCORING_CONFIG_PATH` | packaged `scoring.yaml` | Override weights/thresholds |

To retune the model, copy the packaged
`src/regression_selector/config/scoring.yaml`, edit it, and point
`SCORING_CONFIG_PATH` at your copy — no code change, no rebuild. Bump
`model_version` when you do, so stored results stay attributable.

## Licensing

Nothing in this stack needs a paid subscription or registration for local
use:

| Component | Licence | Cost / registration |
|---|---|---|
| Python, FastAPI, uvicorn, pydantic, PyYAML | PSF / MIT / BSD | Free, none |
| `neo4j` Python driver | Apache 2.0 | Free, none |
| SQLite | Public domain (bundled with Python) | Free, none |
| Neo4j **Community** Edition | GPLv3 | Free, no account needed |
| Docker Engine (Linux) | Apache 2.0 | Free, none |

Two things to be aware of, neither required here:

- **Neo4j Enterprise** (clustering, RBAC, hot backups, multiple databases)
  needs a commercial licence from Neo4j. This MVP uses only Community
  features. Neo4j's hosted **AuraDB** has a free tier but requires a
  signup at <https://neo4j.com/cloud/aura/> — cloud only, not needed for
  localhost.
- **Docker Desktop** (macOS/Windows) is free for personal use, education
  and small business, but requires a paid subscription in companies with
  250+ employees or over $10M revenue — see
  <https://www.docker.com/pricing/>. You can avoid it entirely with
  Option A or Option C, or by using Docker Engine/Podman on Linux.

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
