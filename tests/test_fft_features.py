"""
test_fft_features.py
====================
Tests for the FFT functions used inside the KNIME "Python Script" node
(knime/scripts/fft_features.py, workflow 01_feature_engine).

Idea of every test: build a signal whose answer we know in advance
(for example a sine of amplitude 2.0 at 25 Hz) and check that the
function gives back that answer.

Dataset facts used: 4096 samples per second, 8192 samples per 2-second window.
Run with:  python -m pytest tests/test_fft_features.py -v
"""

import importlib.util
from pathlib import Path

import numpy as np
import pytest

# ---------------------------------------------------------------------------
# Load the KNIME script by its file path. It is a script for a KNIME node, not
# a Python package, so a normal "import" cannot find it. Outside KNIME the
# script skips its main part, so only the three functions are loaded.
# ---------------------------------------------------------------------------
SCRIPT = Path(__file__).resolve().parent.parent / "knime" / "scripts" / "fft_features.py"
_spec = importlib.util.spec_from_file_location("fft_features", SCRIPT)
fft = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fft)

FS = 4096                      # samples per second
N = 8192                       # samples per window (2 seconds)
t = np.arange(N) / FS          # time of every sample, in seconds


def sine(amplitude, freq_hz):
    """A sine wave of the given amplitude and frequency, one window long."""
    return amplitude * np.sin(2 * np.pi * freq_hz * t)


# ---- amplitude_spectrum ----------------------------------------------------

def test_frequency_resolution_is_half_hz():
    # 4096 Hz / 8192 samples = 0.5 Hz between neighbouring FFT bins
    freqs, _ = fft.amplitude_spectrum(np.zeros(N), FS)
    assert freqs[1] - freqs[0] == 0.5
    assert len(freqs) == N // 2 + 1          # 4097 bins from 0 Hz ...
    assert freqs[-1] == FS / 2               # ... up to 2048 Hz (half the sampling rate)


def test_known_sine_amplitude():
    freqs, amps = fft.amplitude_spectrum(sine(2.0, 25), FS)
    assert fft.amplitude_at(freqs, amps, 25) == pytest.approx(2.0, rel=0.01)


def test_two_sines_both_recovered():
    freqs, amps = fft.amplitude_spectrum(sine(2.0, 25) + sine(0.5, 50), FS)
    assert fft.amplitude_at(freqs, amps, 25) == pytest.approx(2.0, rel=0.01)
    assert fft.amplitude_at(freqs, amps, 50) == pytest.approx(0.5, rel=0.01)


def test_offset_removed_at_zero_hz():
    # a constant offset of 10 (sensor bias) must not appear at 0 Hz
    _, amps = fft.amplitude_spectrum(10.0 + sine(2.0, 25), FS)
    assert amps[0] < 1e-6


def test_offset_does_not_change_sine_amplitude():
    freqs, amps_plain = fft.amplitude_spectrum(sine(2.0, 25), FS)
    _, amps_offset = fft.amplitude_spectrum(10.0 + sine(2.0, 25), FS)
    assert fft.amplitude_at(freqs, amps_offset, 25) == pytest.approx(
        fft.amplitude_at(freqs, amps_plain, 25), rel=1e-6)


def test_off_bin_sine_amplitude_close():
    # 25.25 Hz lies half-way between two bins: the Hann window spreads it,
    # so the peak is a little lower (at most about 15 %) but still found
    freqs, amps = fft.amplitude_spectrum(sine(1.0, 25.25), FS)
    assert 0.8 < fft.amplitude_at(freqs, amps, 25.25) <= 1.0


# ---- amplitude_at ----------------------------------------------------------

def test_amplitude_at_outside_range_is_zero():
    # 3000 Hz is above 2048 Hz, the highest frequency the FFT can show
    freqs, amps = fft.amplitude_spectrum(sine(2.0, 25), FS)
    assert fft.amplitude_at(freqs, amps, 3000) == 0.0


def test_amplitude_at_picks_tallest_peak_in_band():
    # a small sine (0.3) sits exactly on the target 25 Hz, a big one (1.0) at 26 Hz,
    # still inside the +/- 1 Hz band: the answer must be the big one, not the
    # value of the nearest bin (the real speed is never exactly on a bin)
    freqs, amps = fft.amplitude_spectrum(sine(0.3, 25) + sine(1.0, 26), FS)
    assert fft.amplitude_at(freqs, amps, 25) == pytest.approx(1.0, rel=0.01)


# ---- periodicity -----------------------------------------------------------

def test_periodicity_of_pure_tone_is_one():
    # all the energy sits at 1x the rotation frequency (25 Hz = 1500 RPM)
    freqs, amps = fft.amplitude_spectrum(sine(1.0, 25), FS)
    assert fft.periodicity(freqs, amps, f_rot=25) == pytest.approx(1.0, abs=0.01)


def test_periodicity_of_noise_is_small():
    # random noise spreads its energy over all frequencies
    noise = np.random.default_rng(0).normal(size=N)
    freqs, amps = fft.amplitude_spectrum(noise, FS)
    assert fft.periodicity(freqs, amps, f_rot=25) < 0.05


def test_periodicity_of_constant_signal_is_zero():
    # a flat signal has no energy at all: answer 0, not a division by zero
    freqs, amps = fft.amplitude_spectrum(np.full(N, 5.0), FS)
    assert fft.periodicity(freqs, amps, f_rot=25) == 0.0
