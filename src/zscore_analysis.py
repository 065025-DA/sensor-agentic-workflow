"""
zscore_analysis.py
==================
Purpose : Detect unusual windows with the z-score, in two ways:
          1. state-aware z-score  (compare with healthy windows of the SAME speed state)
          2. global z-score        (compare with ALL healthy windows; shown only
                                    to prove why state-awareness is needed)

z-score formula:
            z = (value - mean_of_healthy) / std_of_healthy
    It answers: "how many standard deviations away from normal is this?"
    |z| > 3 is unusual (a healthy value lands there well under 1% of the time
    if the data are roughly bell-shaped).

The same function is used for any feature:
    - with <thread>_rms     it is the classic "z-score method"
    - with <thread>_amp_1x  it scores the FFT feature (the "FFT method")
So the ONLY difference between the two methods is WHICH number is scored:
overall loudness (time domain) vs the 1x peak (frequency domain).
"""

import numpy as np

import config


def fit_baseline_stats(baseline_table, feature):
    """
    Mean and standard deviation of `feature` in the healthy baseline,
    per speed state and overall. Returns a small dictionary.
    """
    stats = {"global": _mean_std(baseline_table[feature])}
    for state, group in baseline_table.groupby("state"):
        stats[state] = _mean_std(group[feature])
    return stats


def _mean_std(series):
    std = float(series.std())
    return {"mean": float(series.mean()), "std": std if std > 0 else 1e-12}  # avoid divide-by-zero


def zscores(table, feature, stats, by_state=True):
    """z-score of every window. by_state=False uses the global baseline."""
    if not by_state:
        s = stats["global"]
        return ((table[feature] - s["mean"]) / s["std"]).to_numpy()
    z = np.empty(len(table))
    for i, (value, state) in enumerate(zip(table[feature], table["state"])):
        s = stats.get(state, stats["global"])          # fall back to global if a state is unseen
        z[i] = (value - s["mean"]) / s["std"]
    return z


def flag_anomalies(z, threshold=None):
    """True where the window is unusual. Unbalance only INCREASES vibration,
    so a one-sided test (z > threshold) is used."""
    threshold = config.Z_THRESHOLD if threshold is None else threshold
    return z > threshold
