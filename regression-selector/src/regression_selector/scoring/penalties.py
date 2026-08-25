"""Penalties (spec §15), applied after the weighted score (spec §10)."""

from __future__ import annotations

from ..domain.models import TestCase
from .config import DurationBand, FlakinessBand, ScoringConfig


def _flakiness_penalty(rate: float, bands: list[FlakinessBand]) -> float:
    for band in sorted(bands, key=lambda b: b.max_rate):
        if rate <= band.max_rate:
            return band.penalty
    return bands[-1].penalty if bands else 0.0


def _duration_penalty(seconds: float, bands: list[DurationBand]) -> float:
    for band in sorted(bands, key=lambda b: b.max_seconds):
        if seconds <= band.max_seconds:
            return band.penalty
    return bands[-1].penalty if bands else 0.0


def compute_penalty(test: TestCase, config: ScoringConfig) -> float:
    return _flakiness_penalty(
        test.flakiness_rate, config.flakiness_bands
    ) + _duration_penalty(test.avg_duration_sec, config.duration_bands)
