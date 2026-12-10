import subprocess
import threading
import sys
from types import SimpleNamespace

import pytest

import config
from src import knime_runner


@pytest.fixture
def analysis_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "KNIME_IO_DIR", tmp_path)
    monkeypatch.setattr(config, "KNIME_MODE", "manual")
    monkeypatch.setattr(config, "KNIME_TIMEOUT_SECONDS", 5)   # keep manual-mode tests quick
    knime_runner.write_control({sensor: "fft" for sensor in config.VIBRATION_COLUMNS})
    (tmp_path / "severity_rf_model.zip").touch()
    return tmp_path


def write_outputs(workspace):
    for name in ("states.csv", "window_results.csv"):
        (workspace / name).write_text("output")


def test_previous_manual_outputs_cannot_satisfy_next_run(analysis_workspace, monkeypatch):
    knime_writes_later(lambda: write_outputs(analysis_workspace))
    assert "manually" in knime_runner.run_workflow(config.WORKFLOW_ANALYSIS)
    monkeypatch.setattr(config, "KNIME_TIMEOUT_SECONDS", 1)
    knime_writes_later(lambda: (analysis_workspace / "states.csv").touch())
    with pytest.raises(RuntimeError, match="window_results.csv"):
        knime_runner.run_workflow(config.WORKFLOW_ANALYSIS)


@pytest.mark.parametrize("failure", ["exit", "timeout"])
def test_batch_failure_preserves_diagnostics(analysis_workspace, monkeypatch, failure):
    monkeypatch.setattr(config, "KNIME_MODE", "batch")
    monkeypatch.setattr(config, "KNIME_EXECUTABLE", sys.executable)
    monkeypatch.setattr(config, "KNIME_WORKFLOWS_DIR", analysis_workspace)
    (analysis_workspace / config.WORKFLOW_ANALYSIS).mkdir()

    def batch(command, **kwargs):
        write_outputs(analysis_workspace)
        if failure == "timeout":
            raise subprocess.TimeoutExpired(command, 1, output=b"KNIME diagnostic")
        return subprocess.CompletedProcess(command, 1, "KNIME diagnostic", "")

    monkeypatch.setattr(knime_runner.subprocess, "run", batch)
    with pytest.raises(RuntimeError, match="exit code 1|timed out"):
        knime_runner.run_workflow(config.WORKFLOW_ANALYSIS)
    assert not (analysis_workspace / "states.csv").exists()
    assert not (analysis_workspace / "window_results.csv").exists()
    assert "KNIME diagnostic" in (analysis_workspace / "02_analysis_engine_batch.log").read_text()


@pytest.mark.parametrize("mode", ["manual", "unknown"])
def test_preflight_leaves_existing_outputs_untouched(analysis_workspace, monkeypatch, mode):
    write_outputs(analysis_workspace)
    knime_runner.write_control()
    monkeypatch.setattr(config, "KNIME_MODE", mode)
    monkeypatch.setattr("builtins.input", lambda: pytest.fail("Preflight must fail before waiting for KNIME"))
    with pytest.raises(RuntimeError, match="control|mode"):
        knime_runner.run_workflow(config.WORKFLOW_ANALYSIS)
    assert (analysis_workspace / "states.csv").read_text() == "output"


def test_lock_excludes_another_process_and_releases_on_exception(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "KNIME_IO_DIR", tmp_path)
    control = tmp_path / "control.csv"
    control.write_text("original control")
    command = [sys.executable, "-c", """
import sys
from pathlib import Path
import config
from src import knime_runner
config.KNIME_IO_DIR = Path(sys.argv[1])
try:
    with knime_runner.io_lock():
        knime_runner.io_path('control.csv').write_text('updated control')
except knime_runner.KnimeBusyError:
    sys.exit(23)
""", str(tmp_path / ".." / tmp_path.name)]
    with pytest.raises(ValueError, match="release"):
        with knime_runner.io_lock():
            assert subprocess.run(command, check=False).returncode == 23
            assert control.read_text() == "original control"
            raise ValueError("release")
    subprocess.run(command, check=True)
    assert control.read_text() == "updated control"


@pytest.mark.parametrize("mode,model", [
    ("manual", "severity_rf_model.zip"), ("simulate", "severity_rf_model.joblib"),
])
def test_training_requires_a_new_model(tmp_path, monkeypatch, mode, model):
    monkeypatch.setattr(config, "KNIME_IO_DIR", tmp_path)
    monkeypatch.setattr(config, "KNIME_MODE", mode)
    (tmp_path / model).write_bytes(b"previous training")
    for level in range(5):
        (tmp_path / f"features_level_{level}.csv").write_text("staged features")

    def write_metrics(*_):
        for name in ("model_accuracy.csv", "confusion_matrix.csv"):
            (tmp_path / name).write_text("fresh metrics")

    monkeypatch.setattr(config, "KNIME_TIMEOUT_SECONDS", 1)
    if mode == "manual":
        knime_writes_later(write_metrics)
    monkeypatch.setitem(sys.modules, "tests.simulate_knime", SimpleNamespace(simulate=write_metrics))
    with pytest.raises(RuntimeError, match=model):
        knime_runner.run_workflow(config.WORKFLOW_TRAINING)
    assert not (tmp_path / model).exists()


def test_missing_training_features_preserve_existing_model(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "KNIME_IO_DIR", tmp_path)
    monkeypatch.setattr(config, "KNIME_MODE", "manual")
    model = tmp_path / "severity_rf_model.zip"
    model.write_bytes(b"previous training")
    monkeypatch.setattr("builtins.input", lambda: pytest.fail("Preflight must fail before waiting for KNIME"))
    with pytest.raises(FileNotFoundError, match="features_level_0.csv"):
        knime_runner.run_workflow(config.WORKFLOW_TRAINING)
    assert model.read_bytes() == b"previous training"


def knime_writes_later(action, seconds=0.3):
    """Pretend KNIME finishes a little later, while Python is waiting."""
    timer = threading.Timer(seconds, action)
    timer.start()
    return timer


def test_manual_mode_waits_for_knime_files_not_for_enter(analysis_workspace, monkeypatch):
    # A stray Enter in the api.py terminal must not end the wait (bug of 10 Dec 2026).
    monkeypatch.setattr("builtins.input", lambda *_: pytest.fail("manual mode must not wait for Enter"))
    monkeypatch.setattr(config, "KNIME_TIMEOUT_SECONDS", 5)
    knime_writes_later(lambda: write_outputs(analysis_workspace))
    assert "manually" in knime_runner.run_workflow(config.WORKFLOW_ANALYSIS)
    assert (analysis_workspace / "window_results.csv").read_text() == "output"


def test_manual_mode_gives_up_with_a_clear_message(analysis_workspace, monkeypatch):
    monkeypatch.setattr(config, "KNIME_TIMEOUT_SECONDS", 0.5)
    with pytest.raises(RuntimeError, match="window_results.csv"):
        knime_runner.run_workflow(config.WORKFLOW_ANALYSIS)
