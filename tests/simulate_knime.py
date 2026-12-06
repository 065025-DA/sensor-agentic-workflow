"""
tests/simulate_knime.py
=======================
TESTING ONLY. Writes the same output files, with the same columns, that the
three KNIME workflows write, using the reference Python engine. This lets the
agent side be tested on a computer without KNIME (KNIME_MODE=simulate).

Results produced this way are NEVER used in the report: every run made in
this mode is labelled "SIMULATED" in its .md files.

Output contracts (must match docs/13_KNIME_BUILD_GUIDE.md):

01_feature_engine -> features_input.csv, features_baseline.csv
    window_id, rpm_mean, rpm_std, Vibration_k_rms, Vibration_k_amp_1x,
    Vibration_k_amp_2x, Vibration_k_periodicity                  (k = 1..3)

02_analysis_engine -> window_results.csv, states.csv
    window_results: window_id, rpm_mean, Cluster, Vibration_k_rms,
                    Vibration_k_amp_1x, z_rms_k, z_fft_k, z_global_k, flag_k,
                    Prediction (level)
    states:         Cluster, rpm_centre

03_model_training -> model_accuracy.csv, confusion_matrix.csv
"""

import numpy as np
import pandas as pd

import config
from reference_python.data_loader import load_sensor_file
from reference_python.windowing import build_window_table
from reference_python.zscore_analysis import fit_baseline_stats, zscores
from src.knime_runner import io_path

FEATURE_COLS = ["window_id", "rpm_mean", "rpm_std"] + [
    f"Vibration_{k}_{s}" for k in (1, 2, 3) for s in ("rms", "amp_1x", "amp_2x", "periodicity")
]


def simulate(name):
    {config.WORKFLOW_FEATURES: _features,
     config.WORKFLOW_ANALYSIS: _analysis,
     config.WORKFLOW_TRAINING: _training}[name]()


def _features():
    for src, dst in (("current_input.csv", "features_input.csv"),
                     ("current_baseline.csv", "features_baseline.csv")):
        table = build_window_table(load_sensor_file(io_path(src), max_seconds=0))
        table[FEATURE_COLS].to_csv(io_path(dst), index=False)


def _analysis():
    from sklearn.cluster import KMeans
    from sklearn.ensemble import RandomForestClassifier
    import joblib

    control = pd.read_csv(io_path("control.csv")).iloc[0]
    base = pd.read_csv(io_path("features_baseline.csv"))
    inp = pd.read_csv(io_path("features_input.csv"))

    km = KMeans(n_clusters=config.N_SPEED_STATES, n_init=10, random_state=42).fit(base[["rpm_mean"]])
    base["state"] = [f"cluster_{c}" for c in km.labels_]
    inp["state"] = [f"cluster_{c}" for c in km.predict(inp[["rpm_mean"]])]

    out = inp[["window_id", "rpm_mean", "state"] +
              [f"Vibration_{k}_{s}" for k in (1, 2, 3) for s in ("rms", "amp_1x")]].copy()
    for k in (1, 2, 3):
        t = f"Vibration_{k}"
        rms_stats = fit_baseline_stats(base, f"{t}_rms")
        fft_stats = fit_baseline_stats(base, f"{t}_amp_1x")
        out[f"z_rms_{k}"] = zscores(inp, f"{t}_rms", rms_stats, by_state=True)
        out[f"z_fft_{k}"] = zscores(inp, f"{t}_amp_1x", fft_stats, by_state=True)
        out[f"z_global_{k}"] = zscores(inp, f"{t}_rms", rms_stats, by_state=False)
        z = out[f"z_fft_{k}"] if control[f"method_{k}"] == "fft" else out[f"z_rms_{k}"]
        out[f"flag_{k}"] = (z > float(control["z_threshold"])).astype(int)

    model_file = io_path("severity_rf_model.joblib")
    if model_file.exists():
        model = joblib.load(model_file)
        out["Prediction (level)"] = model.predict(inp[_model_cols()])
    out = out.rename(columns={"state": "Cluster"})
    out.to_csv(io_path("window_results.csv"), index=False)
    centres = pd.DataFrame({"Cluster": [f"cluster_{i}" for i in range(len(km.cluster_centers_))],
                            "rpm_centre": km.cluster_centers_.ravel()})
    centres.to_csv(io_path("states.csv"), index=False)


def _model_cols():
    cols = ["rpm_mean"]
    for k in (1, 2, 3):
        cols += [f"Vibration_{k}_rms", f"Vibration_{k}_amp_1x", f"Vibration_{k}_amp_2x"]
    return cols


def _training():
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score, confusion_matrix
    import joblib

    parts = []
    for level in range(5):
        f = io_path(f"features_level_{level}.csv")
        if f.exists():
            t = pd.read_csv(f)
            t["level"] = level
            parts.append(t)
    data = pd.concat(parts)
    test = (data["window_id"] // 15) % 3 == 2
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(data.loc[~test, _model_cols()], data.loc[~test, "level"])
    pred = model.predict(data.loc[test, _model_cols()])
    joblib.dump(model, io_path("severity_rf_model.joblib"))
    pd.DataFrame([{"Accuracy": accuracy_score(data.loc[test, "level"], pred)}]).to_csv(
        io_path("model_accuracy.csv"), index=False)
    levels = sorted(data["level"].unique())
    cm = pd.DataFrame(confusion_matrix(data.loc[test, "level"], pred, labels=levels),
                      index=[str(l) for l in levels], columns=[str(l) for l in levels])
    cm.to_csv(io_path("confusion_matrix.csv"))
