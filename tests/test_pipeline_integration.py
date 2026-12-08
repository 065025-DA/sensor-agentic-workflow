import hashlib
import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest
import requests

import config
from src import jev_client, knime_runner, pipeline


@pytest.fixture
def staged_run(tmp_path, monkeypatch):
    shared, io, runs = (tmp_path / name for name in ("shared", "io", "runs"))
    shared.mkdir()
    monkeypatch.setattr(config, "SHARED_DIR", shared)
    monkeypatch.setattr(config, "KNIME_IO_DIR", io)
    monkeypatch.setattr(config, "KNIME_MODE", "simulate")
    monkeypatch.setattr(config, "RUNS_DIR", runs)
    monkeypatch.setattr(config, "ACTIONS_LOG", runs / "actions_log.csv")
    monkeypatch.setattr(config, "Z_THRESHOLD", 3.0)
    monkeypatch.setattr(config, "WATCH_PROBABILITY", 0.30)
    monkeypatch.setattr(config, "CRITICAL_PROBABILITY", 0.70)
    monkeypatch.setattr(pipeline.plots, "states_plot", lambda *_: None)
    monkeypatch.setattr(pipeline.plots, "zscore_timeline", lambda *_: None)

    features = {"window_id": [0, 1], "rpm_mean": [1100, 1200]}
    for sensor in config.VIBRATION_COLUMNS:
        features[f"{sensor}_rms"] = [1, 1]
        features[f"{sensor}_periodicity"] = [0.1, 0.1]
        features[f"{sensor}_amp_1x"] = [0.1, 0.1]
    for level in (0, 3):
        pd.DataFrame(features).to_csv(shared / f"features_level_{level}.csv", index=False)
    results = pd.DataFrame({
        "window_id": [0, 1], "rpm_mean": [1100, 1200], "Cluster": ["a", "b"],
    })
    for number in (1, 2, 3):
        results[f"z_rms_{number}"] = [3.0, 0.0]
        results[f"z_fft_{number}"] = [3.0, 0.0]
        results[f"flag_{number}"] = [0, 0]
    states = pd.DataFrame({"Cluster": ["b", "a"], "rpm_centre": [1150.0, 1150.0]})

    tables = {"results": results, "states": states}

    def simulate(workflow):
        assert workflow == config.WORKFLOW_ANALYSIS
        tables["results"].to_csv(io / "window_results.csv", index=False)
        tables["states"].to_csv(io / "states.csv", index=False)

    monkeypatch.setitem(sys.modules, "tests.simulate_knime", SimpleNamespace(simulate=simulate))
    return tables


@pytest.mark.parametrize("defect", [
    "empty", "missing", "duplicate", "lost", "unknown_cluster", "duplicate_cluster",
    "bad_centre", "nonfinite", "flag", "severity", "boolean_severity",
])
def test_invalid_analysis_handoff_cannot_publish_action(staged_run, defect):
    results, states = staged_run["results"], staged_run["states"]
    if defect == "empty":
        staged_run["results"] = results.iloc[:0]
    elif defect == "missing":
        staged_run["results"] = results.drop(columns="z_fft_2")
    elif defect == "duplicate":
        results.loc[1, "window_id"] = 0
    elif defect == "lost":
        staged_run["results"] = results.drop(index=1)
    elif defect == "unknown_cluster":
        results.loc[0, "Cluster"] = "unknown"
    elif defect == "duplicate_cluster":
        states.loc[0, "Cluster"] = "a"
    elif defect == "bad_centre":
        states.loc[0, "rpm_centre"] = float("inf")
    elif defect == "nonfinite":
        results.loc[0, "z_rms_1"] = float("inf")
    elif defect == "flag":
        results.loc[0, "flag_1"] = 1
    elif defect == "severity":
        results["Prediction (level)"] = [1.5, 2]
    elif defect == "boolean_severity":
        results["Prediction (level)"] = [False, True]
    with pytest.raises(RuntimeError, match="analysis"):
        pipeline.run("3E.csv", "0E.csv", use_llm=False, use_jev=False, reuse_features=True)
    assert not list(config.RUNS_DIR.glob("*/decision.json"))
    assert not list(config.RUNS_DIR.glob("*/MAINTENANCE_TICKET*"))
    assert not config.ACTIONS_LOG.exists()


def test_invalid_feature_handoff_is_rejected(staged_run):
    path = config.SHARED_DIR / "features_level_3.csv"
    pd.read_csv(path).drop(columns="rpm_mean").to_csv(path, index=False)
    with pytest.raises(RuntimeError, match="features_input.*rpm_mean"):
        pipeline.run("3E.csv", "0E.csv", use_llm=False, use_jev=False, reuse_features=True)
    assert not config.ACTIONS_LOG.exists()


def test_state_order_resolves_both_ties_stably(staged_run):
    staged_run["results"] = staged_run["results"].sort_values("window_id", ascending=False)
    result = pipeline.run("3E.csv", "0E.csv", use_llm=False, use_jev=False, reuse_features=True)
    assert result["operating_state"] == "speed_1"
    assert result["action"]["level"] == "NORMAL"
    assert result["health_source"]["fallback_reason"] == "disabled"
    assert result["explanation_sources"]["decider"] == "template"


def response(answers):
    return Mock(json=Mock(return_value={"answers": answers}))


def test_mixed_decision_provenance(staged_run, monkeypatch):
    monkeypatch.setattr(jev_client.requests, "post", Mock(side_effect=[
        response({"method": {"choice": "fft"}}),
        response({"method": {"choice": "bad"}}),
        requests.Timeout(),
        response({"operating_state": {"choice": "speed_1"}}),
    ]))
    result = pipeline.run("3E.csv", "0E.csv", use_llm=False, use_jev=True, reuse_features=True)
    assert result["jev_enabled"] and result["jev_used"]
    assert result["strategy_sources"]["Vibration_1"]["source"] == "jev"
    assert result["strategy_sources"]["Vibration_1"]["model"] == config.JEV_MODEL
    assert result["strategy_sources"]["Vibration_2"]["fallback_reason"] == "invalid_response"
    assert result["strategy_sources"]["Vibration_3"]["fallback_reason"] == "timeout"
    assert result["health_source"]["fallback_reason"] == "invalid_response"
    assert result["health_source"]["source"] == "rule"
    assert result["p_unbalanced"] == 0
    folder = config.RUNS_DIR / result["run_folder"]
    assert json.loads((folder / "decision.json").read_text()) == result
    assert (folder / "control.csv").read_bytes() == knime_runner.io_path("control.csv").read_bytes()
    digest = hashlib.sha256(knime_runner.io_path("features_input.csv").read_bytes()).hexdigest()
    assert digest in (folder / "01_data_inspector.md").read_text()


def test_probe_failure_provenance(staged_run, monkeypatch):
    monkeypatch.setattr(jev_client.requests, "post", Mock(side_effect=requests.Timeout()))
    result = pipeline.run("3E.csv", "0E.csv", use_llm=False, reuse_features=True)
    assert not result["jev_enabled"] and not result["jev_used"]
    assert result["health_source"]["fallback_reason"] == "probe_timeout"


@pytest.mark.parametrize("probability,action", [(0.6999, "WATCH"), (0.7, "CRITICAL")])
def test_action_threshold_preserves_exact_probability(staged_run, monkeypatch, probability, action):
    monkeypatch.setattr(jev_client.requests, "post", Mock(side_effect=[
        response({"method": {"choice": "fft"}}),
        response({"method": {"choice": "fft"}}),
        response({"method": {"choice": "fft"}}),
        response({
            "operating_state": {"choice": "speed_1"},
            "unbalanced": {"noul": probability},
            "severity": {"score": 3},
        }),
    ]))
    result = pipeline.run("3E.csv", "0E.csv", use_llm=False, use_jev=True, reuse_features=True)
    assert result["p_unbalanced"] == probability
    assert result["action"]["level"] == action
    assert result["health_source"]["source"] == "jev"
    assert result["jev_used"] is True


def test_action_threshold_uses_unrounded_anomaly_rate():
    chosen = {sensor: "fft" for sensor in config.VIBRATION_COLUMNS}
    flags = [1] * 1499 + [0] * 8501
    data = {"state": ["speed_1"] * len(flags)}
    for number in (1, 2, 3):
        data.update({f"flag_{number}": flags, f"z_rms_{number}": flags, f"z_fft_{number}": flags})
    results = pd.DataFrame(data)
    facts = pipeline._summarise_results(results, chosen, {"speed_1": 1200}, "fixture")
    assert facts["anomaly_rate_any"] == pytest.approx(0.1499)


def test_artifact_provenance_supports_python_310(staged_run, monkeypatch):
    monkeypatch.delattr(hashlib, "file_digest", raising=False)
    result = pipeline.run("3E.csv", "0E.csv", use_llm=False, use_jev=False, reuse_features=True)
    folder = config.RUNS_DIR / result["run_folder"]
    digest = hashlib.sha256(knime_runner.io_path("features_input.csv").read_bytes()).hexdigest()
    assert digest in (folder / "01_data_inspector.md").read_text()
