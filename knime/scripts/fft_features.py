# =============================================================================
# fft_features.py  -  code for the KNIME "Python Script" node in workflow
#                     01_feature_engine (inside the "Window Features" component)
#
# Copy this whole file into the node's script editor.
#
# INPUT  (port 0): one row per sensor reading, with columns
#                  window_id, Measured_RPM, Vibration_1, Vibration_2, Vibration_3
# OUTPUT (port 0): one row per 2-second window, with columns
#                  window_id, Vibration_k_amp_1x, Vibration_k_amp_2x,
#                  Vibration_k_periodicity   (k = 1, 2, 3)
#
# Flow variables used (they come from control.csv via Table Row to Variable):
#   sampling_rate   (4096)   window_samples (8192)
#
# Why Python inside KNIME? KNIME's core node set has no FFT node, so the FFT is
# done with NumPy inside KNIME's own Python Script node. Everything around it
# (reading, filtering, windowing, RMS, joining, clustering, z-scores, the
# Random Forest) is done with native KNIME nodes.
#
# Every line is explained in docs/04_FFT_EXPLAINED.md.
# =============================================================================

import numpy as np
import pandas as pd

try:                                             # inside KNIME this import works ...
    import knime.scripting.io as knio
except ImportError:                              # ... outside KNIME (e.g. in pytest) it does not,
    knio = None                                  # so only the functions below are loaded

FS = float(knio.flow_variables.get("sampling_rate", 4096)) if knio else 4096.0   # samples per second
N = int(knio.flow_variables.get("window_samples", 8192)) if knio else 8192        # samples per window (2 s)
THREADS = ["Vibration_1", "Vibration_2", "Vibration_3"]          # the three sensor threads


def amplitude_spectrum(signal, fs):
    """One-sided amplitude spectrum: a sine of amplitude A shows up as A."""
    x = np.asarray(signal, dtype=float)          # 1. plain array of decimal numbers
    n = len(x)                                   # 2. number of samples in the window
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


# ---- main part: run once per window (only inside KNIME) -----------------
def main():
    df = knio.input_tables[0].to_pandas()            # KNIME table -> pandas DataFrame

    rows = []
    for window_id, w in df.groupby("window_id"):     # one group = one 2-second window
        if len(w) < N:                               # skip the incomplete last window
            continue
        f_rot = w["Measured_RPM"].mean() / 60.0      # rotation frequency in Hz (RPM / 60)
        row = {"window_id": int(window_id)}
        for t in THREADS:
            freqs, amps = amplitude_spectrum(w[t].to_numpy(), FS)
            row[f"{t}_amp_1x"] = amplitude_at(freqs, amps, f_rot)         # unbalance indicator
            row[f"{t}_amp_2x"] = amplitude_at(freqs, amps, 2 * f_rot)
            row[f"{t}_periodicity"] = periodicity(freqs, amps, f_rot)
        rows.append(row)

    out = pd.DataFrame(rows)
    out["window_id"] = out["window_id"].astype("int32")   # KNIME "Number (integer)", same type as in the Joiner
    knio.output_tables[0] = knio.Table.from_pandas(out)   # pandas -> KNIME table


if knio is not None:
    main()
