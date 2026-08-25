"""Test Risk (spec §13). Calculated once per TestCase and cached by
test_id -- caching lives in the pipeline layer.

"Business criticality is included at the Change and Test scopes; do not add
a third standalone business-criticality factor to the final score" -- this
module only ever contributes TestCase.business_criticality here; Change's
business_criticality is scored separately inside Change Risk.
"""

from __future__ import annotations

from ..domain.models import TestCase
from .config import ScoringConfig


def compute_test_risk(test: TestCase, config: ScoringConfig) -> float:
    weights = config.test_risk_weights
    total = (
        weights["historical_product_failure"] * (test.product_failure_rate * 100)
        + weights["defect_detection_effectiveness"] * test.defect_detection_score
        + weights["business_criticality"] * test.business_criticality
        + weights["escaped_defect_association"] * test.escaped_defect_score
        + weights["coverage_uniqueness"] * test.coverage_uniqueness_score
    )
    return round(total, 2)
