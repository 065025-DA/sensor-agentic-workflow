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
    manual   : Python prints which workflow to run, you click "Execute all"
               in KNIME, then press Enter. Safe fallback for the demo.
    simulate : TESTING ONLY. tests/simulate_knime.py writes files with the
               same columns, so the Python side can be tested on a machine
               without KNIME. Every run log says SIMULATED if this was used.
"""

import shutil
import subprocess
import time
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


def run_workflow(name):
    """Run one KNIME workflow in the configured mode; return a short status text."""
    started = time.time()
    mode = config.KNIME_MODE

    if mode == "simulate":
        from tests.simulate_knime import simulate
        simulate(name)
        status = "SIMULATED (Python stand-in, not KNIME - testing only)"

    elif mode == "manual":
        print(f"\n>>> In KNIME, open workflow '{name}', click 'Execute all' (double arrow), "
              f"wait until every node is green, then press Enter here.")
        input()
        status = "KNIME (run manually in the KNIME window)"

    else:  # batch
        workflow_dir = config.KNIME_WORKFLOWS_DIR / name
        command = [
            str(config.KNIME_EXECUTABLE),
            "-nosplash", "-reset", "-nosave", "-consoleLog",
            "-application", "org.knime.product.KNIME_BATCH_APPLICATION",
            f"-workflowDir={workflow_dir}",
            # A separate workspace, so batch mode works even while the KNIME window is open.
            f"-data={config.KNIME_IO_DIR / 'batch_workspace'}",
        ]
        print(f"[knime] running {name} in batch mode ...")
        result = subprocess.run(command, capture_output=True, text=True,
                                timeout=config.KNIME_TIMEOUT_SECONDS)
        (config.KNIME_IO_DIR / f"{name}_batch.log").write_text(
            (result.stdout or "") + "\n" + (result.stderr or ""), encoding="utf-8")
        status = f"KNIME batch mode (exit code {result.returncode})"

    _wait_for_outputs(name, started)
    return status


def _wait_for_outputs(name, started):
    """Check that KNIME wrote fresh output files (newer than the start of this step)."""
    deadline = time.time() + (5 if config.KNIME_MODE != "batch" else config.KNIME_TIMEOUT_SECONDS)
    files = [io_path(f) for f in EXPECTED_OUTPUTS[name]]
    while time.time() < deadline:
        if all(f.exists() and f.stat().st_mtime >= started - 1 for f in files):
            return
        time.sleep(2)
    missing = [f.name for f in files if not (f.exists() and f.stat().st_mtime >= started - 1)]
    raise RuntimeError(
        f"KNIME workflow '{name}' did not produce fresh {missing} in {config.KNIME_IO_DIR}. "
        f"Check the workflow (all nodes green?) and knime_io/{name}_batch.log. "
        f"Tip: set KNIME_MODE=manual to run it by hand."
    )


def reuse_shared_features(input_file, baseline_file):
    """
    Instead of running 01_feature_engine on the raw files, copy the feature
    tables that were already made (by the college computer) from shared/.
    3E.csv -> shared/features_level_3.csv. Used with --reuse-features.
    """
    for src, dst in ((input_file, "features_input.csv"), (baseline_file, "features_baseline.csv")):
        level = Path(src).name[0]
        shared = config.SHARED_DIR / f"features_level_{level}.csv"
        if not shared.exists():
            raise FileNotFoundError(f"{shared} not found. Pull the latest shared/ folder from GitHub.")
        shutil.copyfile(shared, io_path(dst))
    model = config.SHARED_DIR / "severity_rf_model.zip"
    if model.exists():
        shutil.copyfile(model, io_path("severity_rf_model.zip"))
    return "KNIME features reused from shared/ (made by 01_feature_engine on the college computer)"


def read_output(name):
    """Load a CSV written by KNIME."""
    return pd.read_csv(io_path(name))
