"""
plots.py
========
Purpose : Save the pictures that make the analysis easy to explain in the
          report and the viva. All plots go into the run folder.

    spectrum_comparison.png  FFT of a healthy window vs the input window at a
                             similar speed - the 1x peak difference is the
                             whole story of unbalance detection.
    zscore_timeline.png      z-scores over time for the z-score method and the
                             FFT method, with the threshold line.
    states.png               RPM over time coloured by detected speed state.
"""

import matplotlib
matplotlib.use("Agg")                 # draw to files, no screen needed (works on servers too)
import matplotlib.pyplot as plt
import numpy as np

import config
from src.fft_analysis import amplitude_spectrum


def spectrum_comparison(baseline_df, input_df, baseline_table, input_table, thread, run_dir):
    fs = config.SAMPLING_RATE_HZ
    size = int(config.WINDOW_SECONDS * fs)
    # Pick the input window in the middle, then the baseline window closest in speed.
    i = len(input_table) // 2
    rpm = input_table.loc[i, "rpm_mean"]
    j = int((baseline_table["rpm_mean"] - rpm).abs().idxmin())

    f_in, a_in = amplitude_spectrum(input_df[thread].to_numpy()[i * size:(i + 1) * size], fs)
    f_bl, a_bl = amplitude_spectrum(baseline_df[thread].to_numpy()[j * size:(j + 1) * size], fs)

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(f_bl, a_bl, label=f"healthy baseline ({baseline_table.loc[j, 'rpm_mean']:.0f} RPM)", alpha=0.8)
    ax.plot(f_in, a_in, label=f"input file ({rpm:.0f} RPM)", alpha=0.8)
    ax.axvline(rpm / 60, color="red", linestyle="--", linewidth=1, label="rotation frequency (1x)")
    ax.set_xlim(0, 150)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Amplitude")
    ax.set_title(f"FFT spectrum, {thread}")
    ax.legend()
    fig.tight_layout()
    path = run_dir / "spectrum_comparison.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def zscore_timeline(input_table, thread, run_dir):
    fig, ax = plt.subplots(figsize=(9, 4))
    t = input_table["start_s"]
    ax.plot(t, input_table[f"{thread}_z_rms"], label="z-score method (overall level)", alpha=0.8)
    ax.plot(t, input_table[f"{thread}_z_fft"], label="FFT method (1x peak)", alpha=0.8)
    ax.axhline(config.Z_THRESHOLD, color="red", linestyle="--", label=f"threshold z = {config.Z_THRESHOLD}")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("z (vs healthy, same speed state)")
    ax.set_title(f"How unusual each window is, {thread}")
    ax.legend()
    fig.tight_layout()
    path = run_dir / "zscore_timeline.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def states_plot(input_table, run_dir):
    fig, ax = plt.subplots(figsize=(9, 3.5))
    for state, group in input_table.groupby("state"):
        ax.scatter(group["start_s"], group["rpm_mean"], s=8, label=state)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("RPM")
    ax.set_title("Operating states found by KMeans")
    ax.legend()
    fig.tight_layout()
    path = run_dir / "states.png"
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path
