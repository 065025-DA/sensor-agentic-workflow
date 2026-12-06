"""
plots.py
========
Purpose : Save two pictures from KNIME's results into the run folder, for the
          report and the viva. (The FFT spectrum itself is shown with KNIME's
          own Line Plot view in workflow 01 - take a screenshot there.)

    zscore_timeline.png  z-scores over time for the z-score method (overall
                         level) and the FFT method (1x peak), Vibration_1.
    states.png           RPM over time coloured by the speed state KNIME found.
"""

import matplotlib
matplotlib.use("Agg")                 # draw to files, no screen needed
import matplotlib.pyplot as plt

import config


def zscore_timeline(results, run_dir, k=1):
    fig, ax = plt.subplots(figsize=(9, 4))
    t = results["start_s"]
    ax.plot(t, results[f"z_rms_{k}"], label="z-score method (overall level)", alpha=0.8)
    ax.plot(t, results[f"z_fft_{k}"], label="FFT method (1x peak)", alpha=0.8)
    ax.axhline(config.Z_THRESHOLD, color="red", linestyle="--", label=f"threshold z = {config.Z_THRESHOLD}")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("z (vs healthy, same speed state)")
    ax.set_title(f"How unusual each window is, Vibration_{k} (computed in KNIME)")
    ax.legend()
    fig.tight_layout()
    path = run_dir / "zscore_timeline.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def states_plot(results, run_dir):
    fig, ax = plt.subplots(figsize=(9, 3.5))
    for state, group in results.groupby("state"):
        ax.scatter(group["start_s"], group["rpm_mean"], s=8, label=state)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("RPM")
    ax.set_title("Operating states found by KNIME k-Means")
    ax.legend()
    fig.tight_layout()
    path = run_dir / "states.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path
