# Viva notes (Divisha): FFT code and my part, on one page

## The FFT code, line by line (`knime/scripts/fft_features.py`)
**Big idea:** an unbalanced shaft is pushed outward once per turn. At 1500 RPM that is 1500 / 60 = 25 times
a second, so it shows as a peak at 25 Hz: the "1x peak". The FFT tells me how much of each frequency is in
the signal, so I read the height of the 1x peak.

| Code | What it does and why |
|---|---|
| `try: import knime.scripting.io as knio` / `except ImportError: knio = None` | KNIME's bridge to the node's tables. Outside KNIME (pytest) it fails, so only the functions load and can be tested. |
| `FS = 4096`, `N = 8192` | Samples per second; samples per 2-second window (flow variables if present, else these defaults). |
| `x = np.asarray(signal, dtype=float)` | The window's 8192 readings as a plain array of decimals. |
| `x = x - x.mean()` | Remove the average (the DC offset), otherwise a big spike sits at 0 Hz. |
| `w = np.hanning(n)` | Hann taper: a smooth hill, 0 at both ends. Cutting 2-s pieces creates jumps at the edges; the taper removes them, so less **spectral leakage**. |
| `spectrum = np.fft.rfft(x * w)` | FFT of a real signal: 4097 complex numbers, one per frequency (size and timing). |
| `freqs = np.fft.rfftfreq(n, d=1.0 / fs)` | Frequency of each bin: 0, 0.5, 1.0 ... 2048 Hz. Resolution fs / n = 4096 / 8192 = **0.5 Hz**. |
| `amps = 2.0 * np.abs(spectrum) / w.sum()` | Size of each complex number. Divide by the taper's sum to undo the FFT scaling; ×2 because only positive frequencies are kept. A sine of amplitude A then shows as A. |
| `amps[0] = amps[0] / 2.0` | 0 Hz has no mirror twin, so undo the doubling there. |
| `band = (freqs >= target - 1) & (freqs <= target + 1)`; `amps[band].max()` | **amplitude_at:** the tallest peak within ±1 Hz (5 bins), because the speed wobbles and the true frequency rarely sits on a bin. Returns 0.0 if the band is empty (e.g. above 2048 Hz). |
| `energy = amps ** 2`; `total = energy[1:].sum()` | **periodicity:** energy = amplitude². Total energy without 0 Hz. |
| loop `h in (1, 2, 3)`, add `energy[band]` | Energy near 1x, 2x, 3x the rotation frequency, divided by total: 0 to 1. Near 1 = rhythmic (use FFT), near 0 = noise. `if total == 0: return 0.0` avoids dividing by zero for a flat signal. |
| `for window_id, w in df.groupby("window_id")` | **main():** one loop pass per 2-s window; `if len(w) < N: continue` skips the short last one. |
| `f_rot = w["Measured_RPM"].mean() / 60.0` | Rotation frequency of this window in Hz, so the code looks in the right place as the speed changes. |
| `row[f"{t}_amp_1x"]`, `_amp_2x`, `_periodicity` | Three features per thread → 9 FFT columns. |
| `astype("int32")`; `knio.output_tables[0] = ...` | `window_id` as a KNIME integer so the Joiner matches it; hand the table back to KNIME. |

## Likely questions, short answers
- **Why Python inside KNIME?** KNIME's core nodes have no FFT. Everything else in 01 and 03 is native KNIME nodes.
- **Why skip 40960 rows?** 10 s × 4096 = the motor start-up. The real files also had an impossible speed (−240,000,000 RPM) for 1 s there.
- **Why `floor($$ROWINDEX$$ / 8192)`?** Row position divided by 8192 and rounded down gives the same number to each block of 8192 rows = a 2-s window.
- **Why is a GroupBy standard deviation the RMS?** RMS of a signal after removing its mean = its standard deviation.
- **Why 2-s windows?** 0.5 Hz resolution (fine enough for 17–33 Hz rotation), and short enough that the speed is nearly constant.
- **Can aliasing happen?** No: the FFT sees up to 2048 Hz (Nyquist = fs / 2); rotation is at most about 33 Hz.
- **How many windows?** 836 / 838 / 835 / 837 / 838 (0E–4E), 4,184 in total. Equal to floor((rows − 40960) / 8192), so none was lost.
- **How do you know the FFT is correct?** There are 11 pytest tests with known answers. For example, a sine of amplitude 2.0 at 25 Hz comes back as 2.0, an offset leaves 0 Hz empty, and a pure tone has a periodicity of 1. I also broke the code on purpose 8 times, and every break was caught. The script inside KNIME is identical to the tested one.
- **Does the FFT show the unbalance?** Yes. At 1300–1600 RPM, the median 1x amplitude is 0.0015 for 0E and 0.0138 for 4E (about 9×). 1E is almost the same as 0E.
- **Why a Random Forest?** It works well on small numeric tables, needs no scaling, and has native KNIME nodes (Learner, Predictor, Scorer). I used 100 trees and a fixed seed, so it is repeatable.
- **Which features?** 13: `rpm_mean`, plus the RMS, 1x, 2x and periodicity of the 3 threads. (The guide listed 10, without periodicity. The trained model used 13; say so honestly.)
- **Why the block split?** Neighbouring windows are near-copies, so a random split would leak and inflate the accuracy. I held out every third 30-s block: 2,834 train and 1,350 test windows (270 per level), covering all speeds.
- **Result?** Accuracy 0.976, Cohen's kappa 0.970 (chance would be about 0.20). Levels 0 and 4 are almost perfect (269/270, 270/270).
- **Hardest level?** Level 2 (recall 0.919): 21 of its 270 test windows were predicted as level 1. Nearly all errors are between neighbouring levels, and no unbalanced window was called healthy.
- **Problems met?**
  - KNIME batch mode stalled at start-up on the college PC, so I ran 01 and 03 by hand in the KNIME window, with the same results.
  - In 2E, one window (618) has a stuck speed reading of 3015 RPM, so its 1x feature is wrong. That is 1 of 4,184 windows; it is recorded as a limitation, and a fix would be the median RPM per window.
- **Limitations?** One lab rig; unbalance is the only fault; neighbouring blocks can still look alike, so the accuracy may be slightly optimistic.
