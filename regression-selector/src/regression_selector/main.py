"""FastAPI application entrypoint.

Run locally with:
    uvicorn regression_selector.main:app --reload

See regression-selector/README.md for environment variables
(NEO4J_URI/NEO4J_USER/NEO4J_PASSWORD, SCORING_CONFIG_PATH, SQLITE_PATH).
"""

from __future__ import annotations

from fastapi import FastAPI

from .api.routes_candidates import router as candidates_router
from .api.routes_health import router as health_router
from .api.routes_ingest import router as ingest_router

app = FastAPI(
    title="Regression Test Candidate Selection",
    description=(
        "AI-assisted regression test selection: Knowledge Graph + "
        "explainable, deterministic candidate scoring (MVP)."
    ),
    version="0.1.0",
)

app.include_router(health_router)
app.include_router(ingest_router)
app.include_router(candidates_router)
