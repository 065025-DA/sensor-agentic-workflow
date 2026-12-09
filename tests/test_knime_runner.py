"""Agent-to-KNIME control and feature reuse tests."""
import pandas as pd
import config
from src import knime_runner

def test_write_control(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "KNIME_IO_DIR", tmp_path)
    methods = {"Vibration_1": "fft", "Vibration_2": "zscore", "Vibration_3": "fft"}
    returned = knime_runner.write_control(methods)
    table = pd.read_csv(tmp_path / "control.csv")
    assert len(table) == 1
    assert table.loc[0, ["method_1", "method_2", "method_3"]].tolist() == ["fft", "zscore", "fft"]
    assert table.loc[0, "z_threshold"] == config.Z_THRESHOLD
    assert table.loc[0, "window_samples"] == int(config.WINDOW_SECONDS * config.SAMPLING_RATE_HZ)
    assert returned["method_2"] == "zscore"

def test_control_before_decision(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "KNIME_IO_DIR", tmp_path)
    knime_runner.write_control()
    table = pd.read_csv(tmp_path / "control.csv")
    assert table.loc[0, ["method_1", "method_2", "method_3"]].tolist() == ["undecided"] * 3

def test_reuse_shared_without_raw(tmp_path, monkeypatch):
    shared, io = tmp_path / "shared", tmp_path / "io"
    shared.mkdir()
    monkeypatch.setattr(config, "SHARED_DIR", shared)
    monkeypatch.setattr(config, "KNIME_IO_DIR", io)
    (shared / "features_level_0.csv").write_text("rpm_mean\n1200\n")
    (shared / "features_level_3.csv").write_text("rpm_mean\n1800\n")
    (shared / "severity_rf_model.zip").write_bytes(b"test placeholder")
    knime_runner.reuse_shared_features("data/raw/3E.csv", "data/raw/0E.csv")
    assert pd.read_csv(io / "features_input.csv").rpm_mean.tolist() == [1800]
    assert pd.read_csv(io / "features_baseline.csv").rpm_mean.tolist() == [1200]
    assert (io / "severity_rf_model.zip").read_bytes() == b"test placeholder"
