"""
windowing.py
============
Purpose : Cut the long recording into short windows (default 2 seconds) and
          compute a few numbers ("features") for every window.

Why windows?
    In this dataset the motor speed changes during the recording. An FFT over
    the whole 28-minute file would smear all speeds together. Within a
    2-second window the speed is almost constant, so the FFT peak is sharp,
    and each window can be labelled with its own speed state.

Output: one row per window with
    window_id, start_s, rpm_mean, rpm_std
    and for every sensor thread (Vibration_1/2/3):
    <thread>_rms, <thread>_amp_1x, <thread>_amp_2x, <thread>_periodicity
"""

import numpy as np
import pandas as pd

import config
from reference_python.fft_analysis import window_fft_features


def rms(x):
    """Root-mean-square: the 'overall loudness' of a vibration signal."""
    x = np.asarray(x, dtype=float)
    x = x - x.mean()                      # ignore the constant offset
    return float(np.sqrt(np.mean(x ** 2)))


def build_window_table(df):
    """Split a loaded DataFrame into windows and compute features for each."""
    fs = config.SAMPLING_RATE_HZ
    size = int(config.WINDOW_SECONDS * fs)          # samples per window (2 s * 4096 = 8192)
    n_windows = len(df) // size                     # whole windows only; the leftover tail is dropped

    rpm_values = df[config.RPM_COLUMN].to_numpy()
    thread_values = {c: df[c].to_numpy() for c in config.VIBRATION_COLUMNS}

    rows = []
    for i in range(n_windows):
        start, end = i * size, (i + 1) * size
        rpm_win = rpm_values[start:end]
        row = {
            "window_id": i,
            "start_s": round(start / fs, 2),
            "rpm_mean": float(rpm_win.mean()),
            "rpm_std": float(rpm_win.std()),
        }
        for col, values in thread_values.items():
            seg = values[start:end]
            row[f"{col}_rms"] = rms(seg)                              # time-domain feature (for z-score)
            fft_feats = window_fft_features(seg, row["rpm_mean"], fs)   # frequency-domain features (FFT)
            row[f"{col}_amp_1x"] = fft_feats["amp_1x"]
            row[f"{col}_amp_2x"] = fft_feats["amp_2x"]
            row[f"{col}_periodicity"] = fft_feats["periodicity"]
        rows.append(row)

    table = pd.DataFrame(rows)
    # Windows where the motor is clearly speeding up/slowing down give blurred
    # FFT peaks; mark them so they can be reported (they are kept, not hidden).
    table["speed_changing"] = table["rpm_std"] > 0.02 * table["rpm_mean"]
    return table
