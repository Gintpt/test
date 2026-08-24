"""Scoring-config loading and overrides.

The first test here guards a bug that shipped once already: when the
default config path was derived from the *source tree's* layout
(`parents[3]/config`), it resolved correctly in an editable checkout but
pointed at a nonexistent directory in any real `pip install` -- including
the Docker image, which crashed on its first scoring request while the
whole suite stayed green. Asserting the default lives inside the package
is what makes the packaged default install-layout independent.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

import regression_selector
from regression_selector.scoring.config import (
    DEFAULT_CONFIG_PATH,
    load_scoring_config,
    resolve_config_path,
)


def test_default_config_ships_inside_the_installed_package():
    package_dir = Path(regression_selector.__file__).resolve().parent
    assert DEFAULT_CONFIG_PATH.is_relative_to(package_dir), (
        "the default scoring.yaml must live inside the regression_selector "
        "package so it survives a non-editable install; got "
        f"{DEFAULT_CONFIG_PATH} outside {package_dir}"
    )
    assert DEFAULT_CONFIG_PATH.exists()


def test_packaged_default_loads_and_validates():
    config = load_scoring_config()
    assert config.model_version
    assert sum(config.final_score_weights.values()) == pytest.approx(1.0)


def test_explicit_path_beats_env_var(tmp_path, monkeypatch):
    explicit = tmp_path / "explicit.yaml"
    env = tmp_path / "env.yaml"
    explicit.touch()
    env.touch()
    monkeypatch.setenv("SCORING_CONFIG_PATH", str(env))
    assert resolve_config_path(explicit) == explicit


def test_env_var_beats_packaged_default(tmp_path, monkeypatch):
    override = tmp_path / "override.yaml"
    override.touch()
    monkeypatch.setenv("SCORING_CONFIG_PATH", str(override))
    assert resolve_config_path() == override


def test_packaged_default_used_when_nothing_is_set(monkeypatch):
    monkeypatch.delenv("SCORING_CONFIG_PATH", raising=False)
    assert resolve_config_path() == DEFAULT_CONFIG_PATH


def test_overridden_weights_actually_change_scoring(tmp_path, monkeypatch):
    """A copied-and-edited config is the supported way to retune the model
    without touching code or rebuilding (spec §21)."""
    raw = yaml.safe_load(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["model_version"] = "regression-score-test-override"
    raw["final_score_weights"] = {
        "impact_relevance": 0.25,
        "change_risk": 0.25,
        "test_risk": 0.25,
        "candidate_confidence": 0.25,
    }
    override = tmp_path / "scoring.yaml"
    override.write_text(yaml.safe_dump(raw), encoding="utf-8")

    monkeypatch.setenv("SCORING_CONFIG_PATH", str(override))
    config = load_scoring_config()
    assert config.model_version == "regression-score-test-override"
    assert config.final_score_weights["impact_relevance"] == 0.25


def test_missing_config_raises_an_actionable_error(tmp_path, monkeypatch):
    monkeypatch.setenv("SCORING_CONFIG_PATH", str(tmp_path / "nope.yaml"))
    with pytest.raises(FileNotFoundError, match="SCORING_CONFIG_PATH"):
        load_scoring_config()
