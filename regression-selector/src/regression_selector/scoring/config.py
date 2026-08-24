"""Loads `config/scoring.yaml` into a typed, validated ScoringConfig.

Keeping weights/bands/thresholds in one config object (spec §21) means the
scoring modules never hardcode a weight -- every formula takes a
`ScoringConfig` and reads its numbers from there.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, model_validator

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "scoring.yaml"


class PenaltyBand(BaseModel):
    penalty: float


class FlakinessBand(PenaltyBand):
    max_rate: float


class DurationBand(PenaltyBand):
    max_seconds: float


class ThresholdBand(BaseModel):
    min_score: float
    decision: str
    priority: str


class ChangeMagnitudeBands(BaseModel):
    files_changed_ceiling: float
    lines_changed_ceiling: float
    components_changed_ceiling: float


class DependencyRiskBands(BaseModel):
    components_ceiling: float


class HistoricalDefectRiskBands(BaseModel):
    defect_count_12m_ceiling: float
    historical_failure_rate_ceiling: float
    defect_count_weight: float
    failure_rate_weight: float


def _assert_weights_sum_to_one(weights: dict[str, float], name: str) -> None:
    total = sum(weights.values())
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"{name} weights must sum to 1.0, got {total}")


class ScoringConfig(BaseModel):
    model_version: str
    final_score_weights: dict[str, float]
    impact_relevance_weights: dict[str, float]
    change_risk_weights: dict[str, float]
    test_risk_weights: dict[str, float]
    criticality_scale: dict[str, float]
    security_impact_scale: dict[str, float]
    change_magnitude_bands: ChangeMagnitudeBands
    dependency_risk_bands: DependencyRiskBands
    historical_defect_risk_bands: HistoricalDefectRiskBands
    confidence_reliability_by_metadata_type: dict[str, float | None]
    confidence_distance_decay: float
    penalties: dict[str, list[dict[str, Any]]]
    thresholds: list[ThresholdBand]

    @model_validator(mode="after")
    def _validate_weight_sums(self) -> ScoringConfig:
        _assert_weights_sum_to_one(self.final_score_weights, "final_score_weights")
        _assert_weights_sum_to_one(
            self.impact_relevance_weights, "impact_relevance_weights"
        )
        _assert_weights_sum_to_one(self.change_risk_weights, "change_risk_weights")
        _assert_weights_sum_to_one(self.test_risk_weights, "test_risk_weights")
        return self

    @property
    def flakiness_bands(self) -> list[FlakinessBand]:
        return [FlakinessBand.model_validate(b) for b in self.penalties["flakiness"]]

    @property
    def duration_bands(self) -> list[DurationBand]:
        return [
            DurationBand.model_validate(b) for b in self.penalties["execution_duration"]
        ]

    @property
    def thresholds_sorted_desc(self) -> list[ThresholdBand]:
        return sorted(self.thresholds, key=lambda t: t.min_score, reverse=True)


def load_scoring_config(path: str | Path | None = None) -> ScoringConfig:
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with open(config_path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    return ScoringConfig.model_validate(raw)
