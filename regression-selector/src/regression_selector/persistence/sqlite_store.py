"""SQLite result store: the "relational/analytical store" the spec calls
for (spec §3, §21) to hold scoring results and evidence.

Rows are append-only (never UPDATEd). That is what satisfies spec §22:
"Historical results remain reproducible after scoring configuration
changes" -- a row written under `model_version` X keeps exactly the inputs
and outputs computed at that time, even if `config/scoring.yaml` changes
afterwards and a later run writes a new row under model_version Y.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from ..domain.models import ScoreResult

_SCHEMA = """
CREATE TABLE IF NOT EXISTS regression_candidate_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id TEXT NOT NULL,
    change_id TEXT NOT NULL,
    test_id TEXT NOT NULL,
    model_version TEXT NOT NULL,
    impact_relevance REAL NOT NULL,
    change_risk REAL NOT NULL,
    test_risk REAL NOT NULL,
    candidate_confidence REAL NOT NULL,
    penalty REAL NOT NULL,
    final_score REAL NOT NULL,
    decision TEXT NOT NULL,
    priority TEXT NOT NULL,
    strongest_evidence TEXT,
    evidence_channels TEXT NOT NULL,
    computed_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_scores_release ON regression_candidate_scores (release_id);
CREATE INDEX IF NOT EXISTS idx_scores_candidate
    ON regression_candidate_scores (release_id, change_id, test_id);
"""


def _row_to_result(row: sqlite3.Row) -> ScoreResult:
    return ScoreResult(
        release_id=row["release_id"],
        change_id=row["change_id"],
        test_id=row["test_id"],
        model_version=row["model_version"],
        impact_relevance=row["impact_relevance"],
        change_risk=row["change_risk"],
        test_risk=row["test_risk"],
        candidate_confidence=row["candidate_confidence"],
        penalty=row["penalty"],
        final_score=row["final_score"],
        decision=row["decision"],
        priority=row["priority"],
        strongest_evidence=row["strongest_evidence"],
        evidence_channels=json.loads(row["evidence_channels"]),
        computed_at=row["computed_at"],
    )


class ResultStore:
    def __init__(self, db_path: str | Path = "regression_selector.db") -> None:
        # check_same_thread=False: FastAPI runs sync endpoints in a
        # threadpool, so requests sharing one ResultStore (via the
        # lru_cache'd dependency) legitimately come from different
        # threads. Writes are simple single-statement INSERTs.
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def save(self, result: ScoreResult) -> int:
        cursor = self._conn.execute(
            """
            INSERT INTO regression_candidate_scores (
                release_id, change_id, test_id, model_version,
                impact_relevance, change_risk, test_risk, candidate_confidence,
                penalty, final_score, decision, priority,
                strongest_evidence, evidence_channels, computed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result.release_id,
                result.change_id,
                result.test_id,
                result.model_version,
                result.impact_relevance,
                result.change_risk,
                result.test_risk,
                result.candidate_confidence,
                result.penalty,
                result.final_score,
                result.decision,
                result.priority,
                result.strongest_evidence,
                json.dumps(result.evidence_channels),
                result.computed_at,
            ),
        )
        self._conn.commit()
        return cursor.lastrowid

    def latest_for_candidate(
        self, release_id: str, change_id: str, test_id: str
    ) -> ScoreResult | None:
        row = self._conn.execute(
            """
            SELECT * FROM regression_candidate_scores
            WHERE release_id = ? AND change_id = ? AND test_id = ?
            ORDER BY id DESC LIMIT 1
            """,
            (release_id, change_id, test_id),
        ).fetchone()
        return _row_to_result(row) if row else None

    def list_latest_for_release(self, release_id: str) -> list[ScoreResult]:
        """Latest row per (change_id, test_id), ranked by Final Score desc."""
        rows = self._conn.execute(
            """
            SELECT t.* FROM regression_candidate_scores t
            WHERE t.release_id = ?
              AND t.id = (
                  SELECT MAX(t2.id) FROM regression_candidate_scores t2
                  WHERE t2.release_id = t.release_id
                    AND t2.change_id = t.change_id
                    AND t2.test_id = t.test_id
              )
            ORDER BY t.final_score DESC
            """,
            (release_id,),
        ).fetchall()
        return [_row_to_result(row) for row in rows]

    def history_for_candidate(
        self, release_id: str, change_id: str, test_id: str
    ) -> list[ScoreResult]:
        rows = self._conn.execute(
            """
            SELECT * FROM regression_candidate_scores
            WHERE release_id = ? AND change_id = ? AND test_id = ?
            ORDER BY id ASC
            """,
            (release_id, change_id, test_id),
        ).fetchall()
        return [_row_to_result(row) for row in rows]
