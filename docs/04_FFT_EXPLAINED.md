# 04. The FFT code, explained line by line

The FFT runs **inside KNIME**, in the **Python Script** node of workflow `01_feature_engine` (component "Window Features"). KNIME's core node set has no FFT node, so the node runs NumPy's FFT on KNIME's own table. The code is `knime/scripts/window_features.py`.

This document explains that code completely. Every member of the group should be able to explain it without notes.

---

## 4.1 The idea before the code

**Time domain vs frequency domain.** A vibration sensor gives a list of numbers over time: the time domain. The **Fourier transform** rewrites that same signal as a sum of sine waves, telling us *how much of each frequency* the signal contains: the frequency domain. The **Fast Fourier Transform (FFT)** is simply a fast algorithm for doing this on a computer.

**Why it finds unbalance.** An unbalanced shaft is pushed outward once per revolution. At 1500 RPM the shaft turns 1500 / 60 = **25 times per second**, so the unbalance shakes the machine at **25 Hz**. In the spectrum this shows as a peak at 25 Hz, called the **1x peak** (once per revolution). A heavier unbalance gives a taller 1x peak. Random machine noise spreads its energy across all frequencies, so it barely changes that one bin.

**Why a z-score on the raw signal can miss it.** The z-score on RMS measures *total* loudness. If noise is large, a small rise at exactly 25 Hz hardly changes the total. The FFT looks at the 25 Hz bin alone, so the same rise stands out clearly.

**Numbers for this project** (2-second windows):

| Quantity | Formula | Value |
|---|---|---|
| samples per window, n | 2 s x 4096 | 8192 |
| frequency resolution (bin spacing) | fs / n | 0.5 Hz |
| highest frequency visible (Nyquist) | fs / 2 | 2048 Hz |
| number of frequency bins | n / 2 + 1 | 4097 |
| rotation frequency range | 1060/60 to 1900/60 | about 17.7 to 31.7 Hz |

Because 31.7 Hz is far below 2048 Hz, there is no aliasing. (The UCI fan dataset was rejected for exactly this reason.)

---

## 4.2 Imports and settings

```python
import numpy as np
import pandas as pd
try:
    import knime.scripting.io as knio
except ImportError:
    knio = None
FS = 4096
WINDOW = 8192
SKIP = 40960
THREADS = ["Vibration_1", "Vibration_2", "Vibration_3"]
```

| Line | Explanation |
|---|---|
| `import numpy as np` | NumPy: fast maths on arrays, including `np.fft` (the FFT) and `np.hanning` (the Hann window). |
| `import pandas as pd` | pandas: tables in Python; KNIME tables are converted to pandas and back. |
| `import knime.scripting.io as knio` (inside `try`) | KNIME's bridge to the node's input and output tables. Outside KNIME (in pytest) the import fails, `knio` becomes `None`, and only the functions are loaded so they can be tested. |
| `FS = 4096` | sampling rate: 4,096 readings per second. |
| `WINDOW = 8192` | readings per window: 2 s x 4096 = 8192. |
| `SKIP = 40960` | readings dropped at the start: 10 s of motor start-up. |
| `THREADS` | the three sensor columns to analyse. |

## 4.3 `amplitude_spectrum(signal, fs)`

```python
x = np.asarray(signal, dtype=float)          # 1
n = len(x)                                   # 2
x = x - x.mean()                             # 3
w = np.hanning(n)                            # 4
spectrum = np.fft.rfft(x * w)                # 5
freqs = np.fft.rfftfreq(n, d=1.0 / fs)       # 6
amps = 2.0 * np.abs(spectrum) / w.sum()      # 7
amps[0] = amps[0] / 2.0                      # 8
return freqs, amps
```

**Line 1: `x = np.asarray(signal, dtype=float)`**
Converts the input (a pandas column slice or a list) into a NumPy array of decimal numbers. The FFT needs a plain numeric array.

**Line 2: `n = len(x)`**
Number of samples in the window: 8192 for a 2-second window. Needed later for the frequency axis.

**Line 3: `x = x - x.mean()`**
Removes the average value (the "DC offset"). A sensor may read, say, +3 even at rest. That constant shows up as a huge spike at 0 Hz, which leaks into nearby bins and hides small peaks. Subtracting the mean puts the signal around zero, so 0 Hz is empty.

**Line 4: `w = np.hanning(n)`**
Creates the Hann window: 8192 weights shaped like a smooth hill, 0 at both ends and 1 in the middle.
*Why?* The FFT assumes the window repeats forever. A 2-second cut almost never ends exactly where it started, so the "repeated" signal has a jump at the joins. That jump spreads energy into neighbouring frequencies. This is called **spectral leakage**, and it blurs the 1x peak. Fading the edges to zero removes the jump.

**Line 5: `spectrum = np.fft.rfft(x * w)`**
Multiplies the signal by the window, sample by sample (the taper), then runs the FFT. `rfft` = FFT for **r**eal-valued signals (sensor readings are real numbers): it returns only the non-negative frequencies, because for a real signal the negative half is a mirror image. The result is 4097 **complex numbers**, one per frequency. Each complex number holds two facts about that frequency: its **size** (magnitude) and its **timing** (phase). Only the size is needed here.

**Line 6: `freqs = np.fft.rfftfreq(n, d=1.0 / fs)`**
Builds the matching frequency axis. `d` is the time between samples (1/4096 s). The result is `[0, 0.5, 1.0, 1.5, ..., 2048]` Hz, so `freqs[k]` is the frequency of `spectrum[k]`.

**Line 7: `amps = 2.0 * np.abs(spectrum) / w.sum()`**
Turns the complex numbers into amplitudes in the sensor's own unit.
- `np.abs(...)` takes the magnitude of each complex number (drops the phase).
- `/ w.sum()` undoes the scaling of the FFT. The raw FFT value of a sine grows with the number of samples, and the Hann window also reduces the signal's average height (its weights sum to about n/2, roughly 4096, rather than n). Dividing by the sum of the weights corrects for both.
- `2.0 *`: a real sine wave's energy is split equally between a positive and a negative frequency. `rfft` keeps only the positive half, so it is doubled back.

Result: a sine wave of amplitude A appears as a peak of height A. This was tested: a signal `0.5*sin(25 Hz) + 0.2*sin(50 Hz) + 3` gives 0.500 at 25 Hz, 0.200 at 50 Hz and 0 at 0 Hz.

**Line 8: `amps[0] = amps[0] / 2.0`**
The 0 Hz bin has no negative-frequency twin, so it should not have been doubled. This line undoes the doubling for that one bin. (After line 3 it is almost zero anyway.)

---

## 4.4 `amplitude_at(freqs, amps, target_hz, tolerance_hz=1.0)`

```python
band = (freqs >= target_hz - tolerance_hz) & (freqs <= target_hz + tolerance_hz)
return float(amps[band].max()) if band.any() else 0.0
```

| Line | Explanation |
|---|---|
| `band = ...` | A True/False mask selecting the bins within +/- 1 Hz of the target (for example 24 to 26 Hz for a 25 Hz rotation). Five bins, because the bins are 0.5 Hz apart. |
| `return ... max()` | The tallest amplitude inside the band is the 1x amplitude. A band is used instead of one exact bin because the speed wobbles slightly within 2 seconds and the true frequency may fall between bins. |

---

## 4.5 `periodicity(freqs, amps, f_rot, ...)`

```python
energy = amps ** 2
total = energy[1:].sum()
...
for h in harmonics:          # 1, 2, 3
    band = (freqs >= h * f_rot - tolerance_hz) & (freqs <= h * f_rot + tolerance_hz)
    at_rotation += energy[band].sum()
return float(at_rotation / total)
```

| Line | Explanation |
|---|---|
| `energy = amps ** 2` | Energy (power) is proportional to amplitude squared. |
| `total = energy[1:].sum()` | Total energy, skipping the 0 Hz bin. |
| loop over `harmonics` | Adds up the energy near 1x, 2x and 3x the rotation frequency. Rotating faults create these multiples (harmonics). |
| `return at_rotation / total` | A share between 0 and 1. A value of 0.6 means 60% of the vibration is "once-per-turn" rhythm, so the thread is periodic and FFT analysis is appropriate. Close to 0 means the thread is mostly noise. |

This number is one of the two pieces of evidence the Strategy Advisor uses to decide between z-score and FFT.

---

## 4.6 From raw readings to one row per window

```python
def window_row(window_id, rpm, signals, fs=FS):
    rpm_mean = float(np.mean(rpm))
    f_rot = rpm_mean / 60.0
    row = {"window_id": int(window_id), "rpm_mean": rpm_mean, "rpm_std": float(np.std(rpm))}
    for t, x in signals.items():
        x = np.asarray(x, dtype=float)
        row[f"{t}_rms"] = float(np.sqrt(np.mean((x - x.mean()) ** 2)))
        freqs, amps = amplitude_spectrum(x, fs)
        row[f"{t}_amp_1x"] = amplitude_at(freqs, amps, f_rot)
        row[f"{t}_amp_2x"] = amplitude_at(freqs, amps, 2 * f_rot)
        row[f"{t}_periodicity"] = periodicity(freqs, amps, f_rot)
    return row

def build_features(df):
    df = df.iloc[SKIP:]
    n_windows = len(df) // WINDOW
    ...
    for i in range(n_windows):
        a, b = i * WINDOW, (i + 1) * WINDOW
        rows.append(window_row(i, rpm[a:b], {t: s[a:b] for t, s in sig.items()}))
```

| Line | Explanation |
|---|---|
| `rpm_mean = ...` | average speed in this 2-second window |
| `f_rot = rpm_mean / 60.0` | revolutions per minute / 60 = revolutions per second = rotation frequency in Hz. Using the measured speed means the code always looks in the right place, even though the speed changes |
| `rpm_std` | how much the speed changed inside the window |
| `_rms = sqrt(mean((x - mean)^2))` | RMS: the overall vibration level of the window, used by the **z-score method** |
| `amplitude_spectrum(...)` | the spectrum of this sensor in this window |
| `_amp_1x` | height of the once-per-turn peak: **the unbalance indicator**, used by the **FFT method** |
| `_amp_2x` | twice-per-turn peak (misalignment or looseness would raise it); a model feature |
| `_periodicity` | how rhythmic the signal is; evidence for the z-score-or-FFT decision |
| `df.iloc[SKIP:]` | drops the first 10 seconds (motor start-up) |
| `len(df) // WINDOW` | number of complete 2-second windows (the incomplete tail is dropped) |
| `a, b = i * WINDOW, (i + 1) * WINDOW` | first and last reading of window `i` |

At the end of the script, only inside KNIME: `knio.input_tables[0].to_pandas()` takes the table from the CSV Reader,
`build_features` computes the windows, and `knio.output_tables[0] = knio.Table.from_pandas(...)` hands the result back to KNIME.

## 4.7 How the FFT result becomes a decision

1. In KNIME `01_feature_engine`, the Python Script node writes one row per window with speed, RMS and these FFT features.
2. In KNIME `02_analysis_engine`, the Math Formula nodes compute z = (amp_1x - mean_healthy) / std_healthy, using healthy windows **of the same speed state** (from k-Means).
3. The Rule Engine flags a window when z > 3 **if the Strategy Advisor chose FFT for that thread** (`control.csv`).
4. The share of flagged windows goes to the Jev decision model, which returns P(unbalanced) and severity.

## 4.8 Try it yourself (good for the viva)

Run in the project folder (it loads the functions from the KNIME script):

```python
import numpy as np
import importlib.util
spec = importlib.util.spec_from_file_location("wf", "knime/scripts/window_features.py")
wf = importlib.util.module_from_spec(spec); spec.loader.exec_module(wf)
amplitude_spectrum, amplitude_at = wf.amplitude_spectrum, wf.amplitude_at
fs = 4096
t = np.arange(8192) / fs                          # 2 seconds of time stamps
x = 0.5*np.sin(2*np.pi*25*t) + 0.2*np.sin(2*np.pi*50*t) + 3
f, a = amplitude_spectrum(x, fs)
print(amplitude_at(f, a, 25), amplitude_at(f, a, 50))   # about 0.5 and 0.2
```

The FFT recovers exactly the two sine waves that were put in.
