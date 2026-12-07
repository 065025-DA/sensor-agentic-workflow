# 04. The FFT code, explained line by line

The FFT runs **inside KNIME**, in the **Python Script** node of workflow `01_feature_engine` (component "Window Features"). KNIME's core node set has no FFT node, so the node runs NumPy's FFT on KNIME's own table. The code is `knime/scripts/fft_features.py`.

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
import knime.scripting.io as knio
import numpy as np
import pandas as pd

FS = float(knio.flow_variables.get("sampling_rate", 4096))
N = int(knio.flow_variables.get("window_samples", 8192))
THREADS = ["Vibration_1", "Vibration_2", "Vibration_3"]
```

| Line | Explanation |
|---|---|
| `import knime.scripting.io as knio` (inside `try`) | KNIME's bridge: gives the script the node's input tables, output tables and flow variables. Outside KNIME (for example in pytest) this import fails, `knio` becomes `None`, and only the functions are loaded, so they can be tested. |
| `import numpy as np` | NumPy: fast maths on arrays, including `np.fft` (the FFT) and `np.hanning` (the Hann window). |
| `import pandas as pd` | pandas: tables in Python; KNIME tables are converted to pandas and back. |
| `FS = ...` | sampling rate (samples per second). Taken from a flow variable if one exists, otherwise 4096. |
| `N = ...` | samples per window: 2 s x 4096 = 8192. |
| `THREADS = ...` | the three sensor columns to analyse. |

---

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

## 4.6 The main part: one pass per window

In the script this code sits inside `def main():`, which runs only when `knio` exists, i.e. inside KNIME.

```python
df = knio.input_tables[0].to_pandas()
rows = []
for window_id, w in df.groupby("window_id"):
    if len(w) < N:
        continue
    f_rot = w["Measured_RPM"].mean() / 60.0
    row = {"window_id": int(window_id)}
    for t in THREADS:
        freqs, amps = amplitude_spectrum(w[t].to_numpy(), FS)
        row[f"{t}_amp_1x"] = amplitude_at(freqs, amps, f_rot)
        row[f"{t}_amp_2x"] = amplitude_at(freqs, amps, 2 * f_rot)
        row[f"{t}_periodicity"] = periodicity(freqs, amps, f_rot)
    rows.append(row)
out = pd.DataFrame(rows)
out["window_id"] = out["window_id"].astype("int32")
knio.output_tables[0] = knio.Table.from_pandas(out)
```

| Line | Explanation |
|---|---|
| `df = knio.input_tables[0].to_pandas()` | takes the KNIME table arriving at the node (all readings, each tagged with `window_id` by the Math Formula node) as a pandas table |
| `for window_id, w in df.groupby("window_id")` | loops over the 2-second windows; `w` holds the 8192 readings of one window |
| `if len(w) < N: continue` | skips the incomplete last window |
| `f_rot = ... / 60.0` | average RPM of the window divided by 60 = rotation frequency in Hz. Using the measured speed means the code always looks in the right place, even though the speed changes |
| `for t in THREADS` | repeats the analysis for each sensor thread |
| `amplitude_spectrum(...)` | the spectrum of this thread in this window |
| `_amp_1x` | height of the once-per-turn peak: **the unbalance indicator** |
| `_amp_2x` | twice-per-turn peak (misalignment or looseness would raise it); a model feature |
| `_periodicity` | how rhythmic the window is; evidence for the strategy decision |
| `out = pd.DataFrame(rows)` | one row per window |
| `astype("int32")` | makes `window_id` a KNIME integer, matching the GroupBy branch so the Joiner can match them |
| `knio.output_tables[0] = ...` | hands the table back to KNIME as the node's output |

## 4.7 How the FFT result becomes a decision

1. In KNIME `01_feature_engine`, the Joiner combines these FFT features with the per-window speed and RMS from the GroupBy node.
2. In KNIME `02_analysis_engine`, the Math Formula nodes compute z = (amp_1x - mean_healthy) / std_healthy, using healthy windows **of the same speed state** (from k-Means).
3. The Rule Engine flags a window when z > 3 **if the Strategy Advisor chose FFT for that thread** (`control.csv`).
4. The share of flagged windows goes to the Jev decision model, which returns P(unbalanced) and severity.

## 4.8 Try it yourself (good for the viva)

Paste into any Python (the functions are the same as in `knime/scripts/fft_features.py`; this copy runs outside KNIME):

```python
import numpy as np
from reference_python.fft_analysis import amplitude_spectrum, amplitude_at
fs = 4096
t = np.arange(8192) / fs                          # 2 seconds of time stamps
x = 0.5*np.sin(2*np.pi*25*t) + 0.2*np.sin(2*np.pi*50*t) + 3
f, a = amplitude_spectrum(x, fs)
print(amplitude_at(f, a, 25), amplitude_at(f, a, 50))   # about 0.5 and 0.2
```

The FFT recovers exactly the two sine waves that were put in.
