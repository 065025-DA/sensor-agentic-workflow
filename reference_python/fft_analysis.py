"""
fft_analysis.py
===============
Purpose : Turn a short piece of vibration signal (time domain) into a spectrum
          (frequency domain) with the Fast Fourier Transform, and read off the
          numbers that reveal an unbalanced shaft.

Big idea in one sentence:
    An unbalanced shaft wobbles ONCE PER TURN, so its vibration has a strong
    peak at the rotation frequency f_rot = RPM / 60 (called the "1x" peak).
    The FFT tells us how strong that peak is.

Every line is explained in docs/FFT_EXPLAINED.md (the professor asked for a
line-by-line explanation of the FFT code).

REFERENCE COPY for testing. The FFT used in the project runs inside KNIME:
knime/scripts/fft_features.py (same steps, NumPy instead of SciPy).
"""

import numpy as np
from scipy.fft import rfft, rfftfreq
from scipy.signal.windows import hann


def amplitude_spectrum(signal, fs):
    """
    Compute the one-sided amplitude spectrum of a real-valued signal.

    Parameters
    ----------
    signal : 1-D array of vibration values (one window, e.g. 2 s = 8192 values)
    fs     : sampling rate in Hz (4096 for this dataset)

    Returns
    -------
    freqs : array of frequencies in Hz (0 ... fs/2)
    amps  : array of amplitudes, in the same unit as the signal
    """
    x = np.asarray(signal, dtype=float)          # 1. make sure we have a float NumPy array
    n = len(x)                                   # 2. number of samples in the window
    x = x - x.mean()                             # 3. remove the average (DC offset) so 0 Hz does not dominate
    w = hann(n)                                  # 4. Hann taper: fades the edges to zero to reduce "leakage"
    spectrum = rfft(x * w)                       # 5. FFT of the tapered signal (real input -> half spectrum)
    freqs = rfftfreq(n, d=1.0 / fs)              # 6. frequency (Hz) of every FFT bin: 0, fs/n, 2fs/n, ...
    amps = 2.0 * np.abs(spectrum) / w.sum()      # 7. magnitude, scaled so a sine of amplitude A shows as A
    amps[0] = amps[0] / 2.0                      # 8. the 0 Hz bin exists once, so undo the doubling there
    return freqs, amps


def amplitude_at(freqs, amps, target_hz, tolerance_hz=1.0):
    """
    Largest amplitude within +/- tolerance_hz of target_hz.

    Why a tolerance? The speed changes slightly inside a window and the FFT
    bins are fs/n = 0.5 Hz apart, so the true peak may sit one bin away.
    """
    band = (freqs >= target_hz - tolerance_hz) & (freqs <= target_hz + tolerance_hz)
    return float(amps[band].max()) if band.any() else 0.0


def periodicity(freqs, amps, f_rot, tolerance_hz=1.0, harmonics=(1, 2, 3)):
    """
    Share (0..1) of the signal's spectral energy that sits at the rotation
    frequency and its first harmonics. High value = signal is dominated by a
    repeating, once-per-turn pattern = FFT is the right tool.
    """
    energy = amps ** 2                                   # energy is amplitude squared
    total = energy[1:].sum()                             # ignore the 0 Hz bin
    if total == 0:
        return 0.0
    at_rotation = 0.0
    for h in harmonics:                                  # 1x, 2x, 3x the rotation frequency
        band = (freqs >= h * f_rot - tolerance_hz) & (freqs <= h * f_rot + tolerance_hz)
        at_rotation += energy[band].sum()
    return float(at_rotation / total)


def window_fft_features(signal, rpm, fs):
    """
    All FFT numbers for one window of one sensor thread.

    rpm : average rotation speed during this window (from the Measured_RPM column)
    """
    freqs, amps = amplitude_spectrum(signal, fs)
    f_rot = rpm / 60.0                                   # revolutions per minute -> per second (Hz)
    return {
        "f_rot_hz": f_rot,
        "amp_1x": amplitude_at(freqs, amps, f_rot),          # unbalance shows up here
        "amp_2x": amplitude_at(freqs, amps, 2 * f_rot),      # misalignment/looseness would show here
        "periodicity": periodicity(freqs, amps, f_rot),
    }
