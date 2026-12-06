"""
strategy.py
===========
Purpose : Collect the EVIDENCE that decides, for every sensor thread, whether
          the z-score is good enough or the FFT is needed - the exact question
          in the project brief ("is z-score good enough or need FFT").

Two measurements are taken on the healthy baseline, per thread:

1. periodicity (0..1)
   Share of the vibration energy sitting at the rotation frequency and its
   harmonics. High = the signal is a repeating once-per-turn pattern, so a
   fault would hide INSIDE that pattern -> FFT can see it, z-score cannot.

2. speed_dependence (correlation between RMS and RPM, -1..1)
   High = the overall vibration level changes a lot with speed, so a simple
   z-score on loudness confuses "running faster" with "faulty".

Rule of thumb (also given to the decision model as context):
    FFT     if periodicity >= 0.20 or |speed_dependence| >= 0.50
    ZSCORE  otherwise (signal is like random noise around a stable level)

The final choice is made by the Jev decision model (src/jev_client.py), which
receives this evidence; the rule is the documented fallback when Jev is not
running. Either way the decision and its source are written to the run's
02_strategy_advisor.md file.
"""

import numpy as np

import config


def thread_evidence(baseline_table):
    """Return {thread: {"periodicity": .., "speed_dependence": ..}}."""
    evidence = {}
    for col in config.VIBRATION_COLUMNS:
        periodicity = float(np.median(baseline_table[f"{col}_periodicity"]))
        corr = float(np.corrcoef(baseline_table[f"{col}_rms"], baseline_table["rpm_mean"])[0, 1])
        if np.isnan(corr):
            corr = 0.0
        evidence[col] = {
            "periodicity": round(periodicity, 3),
            "speed_dependence": round(corr, 3),
        }
    return evidence


def rule_recommendation(ev):
    """Transparent fallback rule for one thread's evidence."""
    if ev["periodicity"] >= config.PERIODICITY_THRESHOLD:
        return "fft", "signal energy is concentrated at the rotation frequency (periodic)"
    if abs(ev["speed_dependence"]) >= config.SPEED_DEPENDENCE_THRESHOLD:
        return "fft", "overall vibration level depends strongly on speed"
    return "zscore", "signal behaves like noise around a stable level"


def evidence_as_text(thread, ev):
    """Plain-English 'state' handed to the Jev decision model."""
    return (
        f"Sensor thread {thread} on a rotating shaft (vibration sensor, sampled at "
        f"{config.SAMPLING_RATE_HZ} Hz, analysed in {config.WINDOW_SECONDS:.0f}-second windows). "
        f"Measured on healthy baseline data: periodicity = {ev['periodicity']} "
        f"(share of signal energy at the rotation frequency and its harmonics; "
        f"above {config.PERIODICITY_THRESHOLD} means strongly periodic). "
        f"Correlation between vibration level and RPM = {ev['speed_dependence']} "
        f"(above {config.SPEED_DEPENDENCE_THRESHOLD} in absolute value means the level depends on speed). "
        f"An unbalance fault adds vibration exactly at the rotation frequency."
    )
