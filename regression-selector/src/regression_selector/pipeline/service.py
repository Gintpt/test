"""End-to-end regression candidate selection pipeline (spec §19).

    1. Detect new release and baseline.                    -> caller supplies release_id
    2. Ingest observed change metadata.                     -> graph repository (upstream)
    3. Calculate derived metadata (churn, deltas, ...).      -> graph repository (upstream)
    4. Resolve changed entities into Knowledge Graph nodes.  -> graph repository (upstream)
    5. Traverse the graph / identify impacted entities.      -> candidates.paths
    6. Merge evidence into one Change + TestCase candidate.  -> candidates.aggregator
    7. Calculate Impact Relevance and Candidate Confidence.  -> scoring.impact_relevance /
                                                                  scoring.confidence
    8. Retrieve/calculate Change Risk and Test Risk.         -> scoring.change_risk /
                                                                  scoring.test_risk (cached)
    9. Apply penalties and calculate Final Score.            -> scoring.penalties / final_score
    10. Apply mandatory/policy overrides.                     -> scoring.policy
    11. Persist score, evidence, model version and decision.  -> persistence.sqlite_store
    12. Return ranked regression candidates.                  -> this module
"""

from __future__ import annotations

from datetime import UTC, datetime

from ..candidates.aggregator import merge_paths_into_candidates
from ..candidates.paths import find_all_paths
from ..domain.models import Candidate, Change, ScoreBreakdown, ScoreResult
from ..graph.repository import GraphRepository
from ..persistence.sqlite_store import ResultStore
from ..scoring.change_risk import compute_change_risk
from ..scoring.confidence import compute_candidate_confidence
from ..scoring.config import ScoringConfig
from ..scoring.final_score import compute_final_score
from ..scoring.impact_relevance import compute_impact_relevance
from ..scoring.penalties import compute_penalty
from ..scoring.policy import decide
from ..scoring.test_risk import compute_test_risk


class RegressionSelectionService:
    """Orchestrates steps 5-12 of the processing sequence for one release."""

    def __init__(
        self,
        graph: GraphRepository,
        config: ScoringConfig,
        store: ResultStore | None = None,
    ) -> None:
        self.graph = graph
        self.config = config
        self.store = store
        # Change Risk is cached by change_id, Test Risk by test_id (spec
        # §12/§13: "calculate once per Change/... cache by change_id").
        self._change_risk_cache: dict[str, float] = {}
        self._test_risk_cache: dict[str, float] = {}

    def _change_risk(self, change: Change) -> float:
        if change.change_id not in self._change_risk_cache:
            self._change_risk_cache[change.change_id] = compute_change_risk(
                self.graph, change, self.config
            )
        return self._change_risk_cache[change.change_id]

    def _test_risk(self, test_id: str) -> float:
        if test_id not in self._test_risk_cache:
            test = self.graph.get_test_case(test_id)
            if test is None:
                raise KeyError(f"unknown TestCase id: {test_id!r}")
            self._test_risk_cache[test_id] = compute_test_risk(test, self.config)
        return self._test_risk_cache[test_id]

    def score_candidate(self, candidate: Candidate) -> ScoreResult:
        change = self.graph.get_node(candidate.change_id)
        if not isinstance(change, Change):
            raise KeyError(f"unknown Change id: {candidate.change_id!r}")
        test = self.graph.get_test_case(candidate.test_id)
        if test is None:
            raise KeyError(f"unknown TestCase id: {candidate.test_id!r}")

        impact_relevance, _channel_breakdown = compute_impact_relevance(
            candidate, self.config
        )
        change_risk = self._change_risk(change)
        test_risk = self._test_risk(candidate.test_id)
        candidate_confidence = compute_candidate_confidence(candidate)
        penalty = compute_penalty(test, self.config)

        breakdown = ScoreBreakdown(
            impact_relevance=impact_relevance,
            change_risk=change_risk,
            test_risk=test_risk,
            candidate_confidence=candidate_confidence,
            penalty=penalty,
        )
        final_score = compute_final_score(breakdown, self.config)
        decision, priority = decide(final_score, test.mandatory_flag, self.config)

        return ScoreResult(
            release_id=candidate.release_id,
            change_id=candidate.change_id,
            test_id=candidate.test_id,
            model_version=self.config.model_version,
            impact_relevance=impact_relevance,
            change_risk=change_risk,
            test_risk=test_risk,
            candidate_confidence=candidate_confidence,
            penalty=penalty,
            final_score=final_score,
            decision=decision,
            priority=priority,
            strongest_evidence=candidate.strongest_evidence,
            evidence_channels=candidate.evidence_channels,
            computed_at=datetime.now(UTC).isoformat(),
        )

    def select_for_release(self, release_id: str) -> list[ScoreResult]:
        """Run the full pipeline for every Change in a release and return
        ranked (descending Final Score) regression candidates."""
        results: list[ScoreResult] = []
        for change in self.graph.changes_in_release(release_id):
            paths = find_all_paths(self.graph, change, self.config)
            candidates = merge_paths_into_candidates(release_id, change.id, paths)
            for candidate in candidates:
                result = self.score_candidate(candidate)
                if self.store is not None:
                    self.store.save(result)
                results.append(result)

        results.sort(key=lambda r: r.final_score, reverse=True)
        return results
