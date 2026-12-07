import pytest

import config
from src import knime_runner


@pytest.mark.parametrize("name,level", [
    ("0E.csv", 0), ("1E.csv", 1), ("2E.csv", 2), ("3E.csv", 3), ("4E.csv", 4),
    ("30E.csv", None), ("3backup.csv", None), ("3e.csv", None), ("5E.csv", None),
])
def test_dataset_level_exact_name(name, level):
    assert knime_runner.dataset_level(f"data/raw/{name}") == level


@pytest.mark.parametrize("input_name,missing", [
    ("3backup.csv", ""), ("3E.csv", "features_level_0.csv"), ("3E.csv", "severity_rf_model.zip"),
])
def test_reuse_preflights_sources(tmp_path, monkeypatch, input_name, missing):
    shared = tmp_path / "shared"
    io = tmp_path / "io"
    shared.mkdir()
    io.mkdir()
    monkeypatch.setattr(config, "SHARED_DIR", shared)
    monkeypatch.setattr(config, "KNIME_IO_DIR", io)
    monkeypatch.setattr(config, "KNIME_MODE", "batch")
    (io / "features_input.csv").write_text("prior input")
    (io / "severity_rf_model.zip").write_bytes(b"prior model")
    for name in ("features_level_0.csv", "features_level_3.csv", "severity_rf_model.zip"):
        if name != missing:
            (shared / name).write_bytes(b"new artifact")
    with pytest.raises((FileNotFoundError, ValueError)):
        knime_runner.reuse_shared_features(input_name, "0E.csv")
    assert (io / "features_input.csv").read_text() == "prior input"
    assert (io / "severity_rf_model.zip").read_bytes() == b"prior model"


def test_shared_features_reject_incompatible_window_settings(tmp_path, monkeypatch):
    shared = tmp_path / "shared"
    shared.mkdir()
    io = tmp_path / "io"
    monkeypatch.setattr(config, "SHARED_DIR", shared)
    monkeypatch.setattr(config, "KNIME_IO_DIR", io)
    monkeypatch.setattr(config, "KNIME_MODE", "batch")
    monkeypatch.setattr(config, "WINDOW_SECONDS", 10.0)
    for name in ("features_level_0.csv", "features_level_3.csv", "severity_rf_model.zip"):
        (shared / name).write_text("artifact")
    with pytest.raises(ValueError, match="2-second windows"):
        knime_runner.reuse_shared_features("3E.csv", "0E.csv")
    assert not io.exists()
