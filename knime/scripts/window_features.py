# =============================================================================
# window_features.py  -  code for the ONE "Python Script" node of KNIME
#                        workflow 01_feature_engine (short version)
#
# Workflow 01 is:   CSV Reader  ->  Python Script (this code)  ->  CSV Writer
#
# INPUT  (port 0): the raw sensor file as read by the CSV Reader, columns
#                  V_in, Measured_RPM, Vibration_1, Vibration_2, Vibration_3
# OUTPUT (port 0): one row per 2-second window, columns
#                  window_id, rpm_mean, rpm_std,
#                  Vibration_k_rms, Vibration_k_amp_1x, Vibration_k_amp_2x,
#                  Vibration_k_periodicity            (k = 1, 2, 3)
#
# What it does, in order:
#   1. drops the first 10 seconds (motor start-up)
#   2. cuts the signal into 2-second windows (8192 readings each)
#   3. per window: average speed, speed spread, RMS of each sensor
#   4. per window and sensor: FFT -> height of the 1x and 2x peaks, periodicity
#
# Why Python inside KNIME? KNIME's standard nodes have no FFT, so the FFT runs
# here, inside KNIME's own Python Script node. Every FFT line is explained in
# docs/04_FFT_EXPLAINED.md (the brief asks for a line-by-line explanation).
# =============================================================================

import numpy as np
import pandas as pd

try:                                  # inside KNIME this import works ...
    import knime.scripting.io as knio
except ImportError:                   # ... outside KNIME (pytest) it does not,
    knio = None                       # so only the functions below are loaded

FS = 4096            # sampling rate: readings per second
WINDOW = 8192        # readings per window = 2 seconds
SKIP = 40960         # readings to drop at the start = 10 seconds of motor start-up
THREADS = ["Vibration_1", "Vibration_2", "Vibration_3"]   # the three sensors


# ---------------------------------------------------------------------------
# FFT helpers
# ---------------------------------------------------------------------------
def amplitude_spectrum(signal, fs):
    """One-sided amplitude spectrum: a sine of amplitude A shows up as A."""
    x = np.asarray(signal, dtype=float)          # 1. plain array of decimal numbers
    n = len(x)                                   # 2. number of readings in the window
    x = x - x.mean()                             # 3. remove the average (0 Hz offset)
    w = np.hanning(n)                            # 4. Hann taper against spectral leakage
    spectrum = np.fft.rfft(x * w)                # 5. FFT of the tapered signal (real input)
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)       # 6. frequency in Hz of every FFT bin
    amps = 2.0 * np.abs(spectrum) / w.sum()      # 7. magnitude scaled to signal units
    amps[0] = amps[0] / 2.0                      # 8. 0 Hz bin has no mirror: undo doubling
    return freqs, amps


def amplitude_at(freqs, amps, target_hz, tolerance_hz=1.0):
    """Tallest peak within +/- 1 Hz of the target frequency."""
    band = (freqs >= target_hz - tolerance_hz) & (freqs <= target_hz + tolerance_hz)
    return float(amps[band].max()) if band.any() else 0.0


def periodicity(freqs, amps, f_rot, tolerance_hz=1.0):
    """Share (0..1) of signal energy at 1x, 2x and 3x the rotation frequency."""
    energy = amps ** 2                           # energy = amplitude squared
    total = energy[1:].sum()                     # skip the 0 Hz bin
    if total == 0:
        return 0.0
    at_rotation = 0.0
    for h in (1, 2, 3):
        band = (freqs >= h * f_rot - tolerance_hz) & (freqs <= h * f_rot + tolerance_hz)
        at_rotation += energy[band].sum()
    return float(at_rotation / total)


# ---------------------------------------------------------------------------
# One row of features for one window
# ---------------------------------------------------------------------------
def window_row(window_id, rpm, signals, fs=FS):
    """rpm: array of speeds in the window; signals: {sensor name: array}."""
    rpm_mean = float(np.mean(rpm))
    f_rot = rpm_mean / 60.0                      # rotation frequency in Hz (RPM / 60)
    row = {"window_id": int(window_id), "rpm_mean": rpm_mean, "rpm_std": float(np.std(rpm))}
    for t, x in signals.items():
        x = np.asarray(x, dtype=float)
        row[f"{t}_rms"] = float(np.sqrt(np.mean((x - x.mean()) ** 2)))   # overall vibration level
        freqs, amps = amplitude_spectrum(x, fs)
        row[f"{t}_amp_1x"] = amplitude_at(freqs, amps, f_rot)           # unbalance indicator
        row[f"{t}_amp_2x"] = amplitude_at(freqs, amps, 2 * f_rot)
        row[f"{t}_periodicity"] = periodicity(freqs, amps, f_rot)
    return row


def build_features(df):
    """Raw sensor table -> one row per complete 2-second window."""
    df = df.iloc[SKIP:]                          # 1. drop the motor start-up
    n_windows = len(df) // WINDOW                # 2. only complete windows
    rpm = df["Measured_RPM"].to_numpy()
    sig = {t: df[t].to_numpy() for t in THREADS}
    rows = []
    for i in range(n_windows):                   # 3-4. features for each window
        a, b = i * WINDOW, (i + 1) * WINDOW
        rows.append(window_row(i, rpm[a:b], {t: s[a:b] for t, s in sig.items()}))
    out = pd.DataFrame(rows)
    out["window_id"] = out["window_id"].astype("int32")
    return out


# ---- main part: runs only inside KNIME ------------------------------------
if knio is not None:
    raw = knio.input_tables[0].to_pandas()              # KNIME table -> pandas
    knio.output_tables[0] = knio.Table.from_pandas(build_features(raw))   # pandas -> KNIME
