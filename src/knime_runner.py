"""
knime_runner.py
===============
Purpose : The bridge between the agents (Python) and KNIME (the engine).

This is how the agents GUIDE the data-modelling engine, as the brief asks:

    1. prepare_inputs()  copies the chosen sensor files into knime_io/ under
                         fixed names (current_input.csv, current_baseline.csv),
                         so the KNIME CSV Readers never need to change.
    2. write_control()   writes knime_io/control.csv: ONE row with the
                         Strategy Advisor's decisions (z-score or FFT for each
                         thread, threshold, window size). KNIME reads it with
                         CSV Reader -> Table Row to Variable, and the Rule
                         Engine nodes use those variables.
    3. run_workflow()    starts a KNIME workflow and waits for its output files.
    4. read_output()     loads a CSV that KNIME wrote.

Three ways to start KNIME (config.KNIME_MODE):
    batch    : headless, from the command line (KNIME's batch application).
               Fully automatic - used by n8n.
    manual   : Python prints which workflow to run, you click "Reset all"
               and "Execute all" in KNIME, and Python continues by itself
               when KNIME's output files appear (no Enter key: a stray key
               press could end the wait too early). Fallback for the demo.
    simulate : TESTING ONLY. tests/simulate_knime.py writes files with the
               same columns, so the Python side can be tested on a machine
               without KNIME. Every run log says SIMULATED if this was used.
"""

import errno
import math
import os
import shutil
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

import config

# Files each workflow must produce (used to check that KNIME really finished).
EXPECTED_OUTPUTS = {
    config.WORKFLOW_FEATURES: ["features_input.csv", "features_baseline.csv"],
    config.WORKFLOW_ANALYSIS: ["window_results.csv", "states.csv"],
    config.WORKFLOW_TRAINING: ["model_accuracy.csv", "confusion_matrix.csv"],
}


def io_path(name):
    """Full path of a file in the shared knime_io folder."""
    config.KNIME_IO_DIR.mkdir(parents=True, exist_ok=True)
    return config.KNIME_IO_DIR / name


def prepare_inputs(input_file, baseline_file):
    """Copy the two sensor files to the fixed names KNIME reads."""
    shutil.copyfile(input_file, io_path("current_input.csv"))
    shutil.copyfile(baseline_file, io_path("current_baseline.csv"))


def write_control(methods=None):
    """
    Write the one-row control table that steers KNIME.
    methods: {"Vibration_1": "fft", ...}. Before the Strategy Advisor has
    decided, placeholders 'undecided' are written.
    """
    methods = methods or {}
    row = {
        "method_1": methods.get("Vibration_1", "undecided"),
        "method_2": methods.get("Vibration_2", "undecided"),
        "method_3": methods.get("Vibration_3", "undecided"),
        "z_threshold": config.Z_THRESHOLD,
        "window_samples": int(config.WINDOW_SECONDS * config.SAMPLING_RATE_HZ),
        "skip_samples": int(config.SKIP_SECONDS * config.SAMPLING_RATE_HZ),
        "sampling_rate": config.SAMPLING_RATE_HZ,
    }
    pd.DataFrame([row]).to_csv(io_path("control.csv"), index=False)
    return row


class KnimeBusyError(RuntimeError):
    """Another inference run holds the shared KNIME I/O directory."""


@contextmanager
def io_lock():
    """Hold a process-wide advisory file lock for one I/O transaction."""
    path = io_path(".inference.lock").resolve()
    with path.open("a+b") as stream:
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno not in (errno.EACCES, errno.EAGAIN):
                raise
            raise KnimeBusyError(f"KNIME I/O directory is busy: {path.parent}") from error
        yield


def _check_analysis_control():
    control_path = io_path("control.csv")
    try:
        control = pd.read_csv(control_path)
        valid = (
            len(control) == 1
            and all(control.at[0, f"method_{i}"] in ("fft", "zscore") for i in (1, 2, 3))
            and math.isfinite(float(control.at[0, "z_threshold"]))
        )
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise RuntimeError("Cannot read a valid analysis control.csv.") from error
    if not valid:
        raise RuntimeError("Invalid analysis control.csv: set three methods and a finite threshold.")


def run_workflow(name):
    """Run a workflow and accept only files recreated by the current stage."""
    mode = config.KNIME_MODE
    if mode not in ("batch", "manual", "simulate"):
        raise RuntimeError(f"Unknown KNIME mode: {mode}")
    if name not in EXPECTED_OUTPUTS:
        raise RuntimeError(f"Unknown KNIME workflow: {name}")
    if name == config.WORKFLOW_ANALYSIS:
        _check_analysis_control()
        if mode != "simulate" and not io_path("severity_rf_model.zip").is_file():
            raise FileNotFoundError("KNIME analysis requires severity_rf_model.zip.")
    if mode == "batch":
        workflow_dir = config.KNIME_WORKFLOWS_DIR / name
        if not workflow_dir.is_dir():
            raise FileNotFoundError(f"KNIME workflow directory is missing: {workflow_dir}")
        if shutil.which(str(config.KNIME_EXECUTABLE)) is None:
            raise FileNotFoundError(f"KNIME executable was not found: {config.KNIME_EXECUTABLE}")

    output_names = EXPECTED_OUTPUTS[name]
    if name == config.WORKFLOW_TRAINING:
        if mode != "simulate":
            for level in range(5):
                path = io_path(f"features_level_{level}.csv")
                if not path.is_file():
                    raise FileNotFoundError(f"Required KNIME training input is missing: {path}")
        model = "severity_rf_model.joblib" if mode == "simulate" else "severity_rf_model.zip"
        output_names = [*output_names, model]

    expected = [io_path(filename) for filename in output_names]
    for path in expected:
        path.unlink(missing_ok=True)

    try:
        if mode == "simulate":
            from tests.simulate_knime import simulate

            simulate(name)
            status = "SIMULATED (Python stand-in, not KNIME - testing only)"
            deadline = time.monotonic()
        elif mode == "manual":
            # We do NOT wait for Enter: a key pressed earlier in the terminal would end the
            # wait at once (bug seen on 10 Dec 2026 with api.py). The old output files were
            # deleted above, so we simply wait until KNIME writes new ones.
            print(f"\n>>> In KNIME, open workflow '{name}', click 'Reset all', then 'Execute all'. "
                  f"Python continues by itself when KNIME has written {', '.join(output_names)}.",
                  flush=True)
            status = "KNIME (run manually in the KNIME window)"
            deadline = time.monotonic() + config.KNIME_TIMEOUT_SECONDS
            _wait_until_written(expected, deadline)
        else:
            deadline = time.monotonic() + config.KNIME_TIMEOUT_SECONDS
            status = _run_batch(name, workflow_dir, deadline)
        _wait_for_outputs(name, expected, deadline)
    except Exception:
        for path in expected:
            path.unlink(missing_ok=True)
        raise
    return status


def _run_batch(name, workflow_dir, deadline):
    command = [
        str(config.KNIME_EXECUTABLE),
        "-nosplash", "-reset", "-nosave", "-consoleLog",
        "-application", "org.knime.product.KNIME_BATCH_APPLICATION",
        f"-workflowDir={workflow_dir}",
        f"-data={config.KNIME_IO_DIR / 'batch_workspace'}",
    ]
    log = io_path(f"{name}_batch.log")

    def write_log(stdout, stderr):
        parts = (text.decode(errors="replace") if isinstance(text, bytes) else text or ""
                 for text in (stdout, stderr))
        log.write_text("\n".join(parts), encoding="utf-8")

    print(f"[knime] running {name} in batch mode ...")
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                timeout=max(0, deadline - time.monotonic()))
    except subprocess.TimeoutExpired as error:
        write_log(error.stdout, error.stderr)
        raise RuntimeError(f"KNIME workflow '{name}' timed out. See {log}.") from error
    except OSError as error:
        write_log("", str(error))
        raise RuntimeError(f"Could not start KNIME workflow '{name}'. See {log}.") from error
    write_log(result.stdout, result.stderr)
    if result.returncode != 0:
        raise RuntimeError(f"KNIME workflow '{name}' failed with exit code {result.returncode}. See {log}.")
    return f"KNIME batch mode (exit code {result.returncode})"


def _wait_until_written(files, deadline):
    """Manual mode: wait until every file exists, is not empty and has stopped growing
    (same size at two checks in a row), so we never read a file KNIME is still writing."""
    last_sizes = None
    while time.monotonic() < deadline:
        sizes = [path.stat().st_size if path.is_file() else 0 for path in files]
        if all(sizes) and sizes == last_sizes:
            return
        last_sizes = sizes
        time.sleep(0.5)
    # Time is up: _wait_for_outputs then reports which files are missing.


def _wait_for_outputs(name, files, deadline):
    while True:
        missing = [path.name for path in files if not path.is_file() or path.stat().st_size == 0]
        if not missing:
            return
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeError(
                f"KNIME workflow '{name}' did not recreate nonempty {', '.join(missing)} "
                f"in {config.KNIME_IO_DIR}."
            )
        time.sleep(min(0.2, remaining))


def dataset_level(path: str | Path) -> int | None:
    """Return the level for a bundled dataset basename."""
    return {f"{level}E.csv": level for level in range(5)}.get(Path(path).name)


def reuse_shared_features(input_file, baseline_file):
    """
    Instead of running 01_feature_engine on the raw files, copy the feature
    tables that were already made (by the college computer) from shared/.
    3E.csv -> shared/features_level_3.csv. Used with --reuse-features.
    """
    # The bundled tables use the extraction recipe in docs/13_KNIME_BUILD_GUIDE.md.
    if (config.SAMPLING_RATE_HZ, config.WINDOW_SECONDS, config.SKIP_SECONDS) != (4096, 2.0, 10.0):
        raise ValueError(
            "Bundled features use 4096 Hz, 2-second windows and a 10-second startup skip. "
            "Restore those settings or extract new features from raw data."
        )
    copies = []
    for src, dst in ((input_file, "features_input.csv"), (baseline_file, "features_baseline.csv")):
        level = dataset_level(src)
        if level is None:
            raise ValueError(f"Cannot reuse features for {Path(src).name!r}. Use 0E.csv through 4E.csv.")
        copies.append((config.SHARED_DIR / f"features_level_{level}.csv", dst))
    model = config.SHARED_DIR / "severity_rf_model.zip"
    if config.KNIME_MODE != "simulate" or model.is_file():
        copies.append((model, model.name))
    for source, _ in copies:
        if not source.is_file():
            raise FileNotFoundError(f"Required shared artifact is missing: {source}")
    for source, destination in copies:
        shutil.copyfile(source, io_path(destination))
    return "KNIME features reused from shared/ (made by 01_feature_engine on the college computer)"


def read_output(name):
    """Load a CSV written by KNIME."""
    return pd.read_csv(io_path(name))
