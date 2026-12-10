# Report sections (Divisha): Dataset, Windowing and FFT method, Severity model

Written in impersonal past tense for the group report (`docs/11_REPORT_TEMPLATE.md`, sections 3, 4,
6.1, 6.4 and 6.5/7.3). All numbers come from the real data, `shared/` and the KNIME workflows
`knime/workflows/01_feature_engine.knwf` and `03_model_training.knwf`; sources are given in brackets
for checking and can be removed from the final report.

---

## (a) Dataset

### Source
The dataset "Vibration Measurements on a Rotating Shaft at Different Unbalance Strengths" was used.
It was created by Mey, Neudeck, Schneider and Enge-Rosenblatt at Fraunhofer IIS/EAS, Dresden, and
published under the CC BY 4.0 licence (https://fordatis.fraunhofer.de/handle/fordatis/151). It was
downloaded from the Kaggle mirror
(https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft). The
measurements are described in Mey et al., "Machine Learning-Based Unbalance Detection of a Rotating
Shaft Using Vibration Data", IEEE ETFA 2020.

The rig consisted of an electronically commutated DC motor driving a shaft through a roller bearing.
Unbalance was created by small weights fixed at different radii on a holder on the shaft. Three
vibration sensors were recorded at 4096 samples per second, together with the motor speed, while the
speed was varied during each recording. Each file contained the columns `V_in` (controller input
voltage), `Measured_RPM`, `Vibration_1`, `Vibration_2` and `Vibration_3`.

### Files used
The five evaluation ("E") files were used, one per unbalance level. The development ("D") files,
about 107 minutes each, were not used, to keep memory needs within the limits of the computers
available.

| File | Unbalance | Radius (mm) | Mass (g) | Size | Rows | Length | 2-s windows | Speed after start-up (RPM) |
|---|---|---|---|---|---|---|---|---|
| 0E | none (healthy baseline) | - | - | 488.6 MB | 6,893,567 | 28.05 min | 836 | 1024.4-1959.6 |
| 1E | slight | 14 | 3.281 | 490.2 MB | 6,905,907 | 28.10 min | 838 | 1027.8-1963.5 |
| 2E | moderate | 18.5 | 3.281 | 489.2 MB | 6,889,471 | 28.03 min | 835 | 1020.8-1959.3 |
| 3E | high | 23 | 3.281 | 490.3 MB | 6,901,759 | 28.08 min | 837 | 1020.6-1955.3 |
| 4E | severe | 23 | 6.614 | 492.6 MB | 6,914,047 | 28.13 min | 838 | 1027.8-1963.8 |

In total 34.5 million rows (2.45 GB) were processed into 4,184 windows of 2 seconds. In every file the
speed rose from about 1050 to about 1920 RPM and then started a second rise from about 1220 RPM, so
every speed was observed at every unbalance level.

### Data quality
Three irregularities were found while inspecting the raw files:
- In every file, `Measured_RPM` read -240,000,000 for one second (rows 8191-12286). These rows lay
  within the 10-second start-up period and were removed by the start-up filter.
- The last row of 1E was incomplete (missing `Measured_RPM` and `Vibration_3`). It fell in the
  incomplete last window, which was discarded.
- In 2E, `Measured_RPM` was stuck at 3015.1 for one second (window 618). The window's mean speed
  therefore read 2227 RPM instead of about 1460 RPM, and its 1x amplitude was computed at the wrong
  frequency. This affected 1 of 4,184 windows (0.02 %) and was left in the data as a known limitation.

### Why the dataset fitted the brief
| Requirement | How the dataset met it |
|---|---|
| Different threads of sensor data | Three vibration sensors formed three threads, with the speed as an additional feature. |
| Threads denoting different states, none of them anomalous | The speed varied between about 1020 and 1960 RPM in every file. Low and high speed were both healthy states with different vibration levels (healthy RMS of `Vibration_1`: median 0.0017 at 1000-1300 RPM, 0.0092 at 1600-2000 RPM). |
| Anomalies to detect | Four unbalance strengths with known labels allowed every detection to be checked against the truth. |
| "Is the z-score good enough or is an FFT needed?" | Unbalance acts once per revolution, at the rotation frequency (the 1x peak). Because the overall vibration level also rose with speed, a plain z-score on the level was confounded by speed, whereas the FFT isolated the 1x peak. The question was therefore a real one. |
| FFT feasible | At 4096 Hz the spectrum extended to 2048 Hz, far above the rotation frequencies of 17-33 Hz, so aliasing could not occur. |
| Source named by the brief | The data was downloaded from Kaggle. |
| Explainable | "A heavier weight produces a stronger once-per-turn wobble" requires no specialist background. |

### Alternatives rejected
| Dataset | Reason for rejection |
|---|---|
| CWRU bearing data (Case Western Reserve University) | A strong benchmark, but bearing fault frequencies require engineering background to explain, and the data is stored in MATLAB `.mat` files. |
| UCI accelerometer data (cooling fan) | Sampled at only 50 Hz while the fan turns at up to about 32 Hz, so the FFT would alias at high speeds. |
| Real-world power-grid oscillograms (Scientific Data, 2026) | Only about 480 of about 50,000 files were labelled, and the faults are short transients better suited to wavelets than to the FFT. |
| Kaggle pump sensor data | One reading per minute, which makes an FFT of vibration meaningless. |

---

## (b) Windowing and FFT method (KNIME workflow `01_feature_engine`)

### Overview
Feature extraction was carried out in KNIME Analytics Platform 5.12 in the workflow
`01_feature_engine`. Two CSV Reader nodes read the file under analysis (`current_input.csv`) and the
healthy baseline (`current_baseline.csv`, file 0E). Each was passed through an identical component,
"Window Features", and the results were written by two CSV Writer nodes to `features_input.csv` and
`features_baseline.csv`. For the severity model, the workflow was executed once for each of the five
files, and each output was kept as `features_level_0.csv` to `features_level_4.csv`.

### The "Window Features" component, node by node
1. **Column Filter:** `Measured_RPM`, `Vibration_1`, `Vibration_2` and `Vibration_3` were kept; `V_in`
   was excluded because it was not needed.
2. **Row Filter (start-up):** only rows with a row number greater than 40960 were kept. This removed
   the first 10 seconds (10 s x 4096 samples/s), during which the motor was starting.
3. **Math Formula (window number):** the expression `floor($$ROWINDEX$$ / 8192)` was appended as the
   integer column `window_id`. Each block of 8192 consecutive rows (2 seconds) therefore received the
   same number: 0 for the first 8192 rows, 1 for the next 8192, and so on.
4. **GroupBy (speed and RMS per window):** the rows were grouped by `window_id`. The mean, standard
   deviation and count of `Measured_RPM` and the standard deviation of each vibration column were
   computed. The standard deviation of a signal equals the root mean square (RMS) of the signal after
   its mean has been removed, so the native GroupBy node produced the overall vibration level of each
   window.
5. **Column Renamer:** the aggregated columns were renamed to `rpm_mean`, `rpm_std`, `n_samples` and
   `Vibration_1_rms` to `Vibration_3_rms`.
6. **Row Filter (complete windows):** only windows with `n_samples` equal to 8192 were kept. This
   discarded the short last window of each file.
7. **Python Script (FFT features):** KNIME's core node set contains no FFT node, so the FFT was
   computed in KNIME's Python Script node with NumPy, using the script `knime/scripts/fft_features.py`.
   The node received the windowed rows from the Math Formula node and returned one row per complete
   window.
8. **Joiner:** the speed and RMS table (from step 6) and the FFT table (from step 7) were combined
   with an inner join on `window_id`.
9. **Column Filter:** `n_samples` was removed.

The output contained 15 columns per window: `window_id`, `rpm_mean`, `rpm_std` and, for each of the
three threads, the RMS, the 1x amplitude, the 2x amplitude and the periodicity. The number of windows
per file equalled floor((rows - 40960) / 8192) exactly (836, 838, 835, 837 and 838), which confirmed
that every complete window was kept.

### FFT steps (inside the Python Script node)
For each window and each vibration thread, the following steps were applied to the 8192 samples:
1. **Mean removal:** the average of the window was subtracted, so that a constant sensor offset did
   not appear as a large peak at 0 Hz.
2. **Hann window:** the samples were multiplied by a Hann taper, which falls smoothly to zero at both
   ends. This reduced spectral leakage, the smearing of a peak into neighbouring frequencies that is
   caused by cutting the signal into 2-second pieces.
3. **Real FFT:** `numpy.fft.rfft` was applied, giving 4097 complex values for the frequencies 0, 0.5,
   1.0, ..., 2048 Hz. The frequency resolution was fs / n = 4096 / 8192 = 0.5 Hz.
4. **Amplitude scaling:** the magnitudes were multiplied by 2 and divided by the sum of the Hann
   weights, so that a sine wave of amplitude A appeared as a peak of height A (the 0 Hz bin was not
   doubled).
5. **Rotation frequency:** the window's mean speed was converted to the rotation frequency,
   f_rot = `Measured_RPM` / 60 (about 17 to 33 Hz).
6. **Features:**
   - **1x amplitude (`_amp_1x`):** the tallest peak within ±1 Hz of f_rot. This is the unbalance
     indicator.
   - **2x amplitude (`_amp_2x`):** the tallest peak within ±1 Hz of 2 x f_rot.
   - **Periodicity:** the share of the spectral energy (amplitude squared, excluding 0 Hz) lying within
     ±1 Hz of 1x, 2x and 3x f_rot. A value near 1 indicated a rhythmic, once-per-turn signal and a value
     near 0 a noise-like signal.

A band of ±1 Hz was used instead of a single bin because the speed varied slightly within a window, so
the true rotation frequency rarely fell exactly on a bin.

### Verification of the FFT
Before the workflow was built, the FFT functions were tested with 11 automated tests
(`tests/test_fft_features.py`, pytest), written following test-driven development. The tests used
signals with known answers:
- a sine of amplitude 2.0 at 25 Hz was recovered as 2.0 (within 1 %);
- two sines (2.0 at 25 Hz and 0.5 at 50 Hz) were both recovered;
- a constant offset of 10 left no peak at 0 Hz and did not change the sine's amplitude;
- the frequency spacing was 0.5 Hz, with 4097 bins up to 2048 Hz;
- a sine lying between two bins (25.25 Hz) was still found, with at most the expected small loss from the Hann window;
- the tallest peak inside the ±1 Hz band was returned rather than the value of the nearest bin;
- a frequency above 2048 Hz returned 0;
- a pure tone had a periodicity of 1.0, random noise a periodicity below 0.05, and a constant signal a periodicity of 0.

To show that the tests could detect errors, eight deliberate faults were introduced into the FFT code
one at a time, for example removing the mean subtraction or the factor 2. Every fault was detected by
at least one test. The script stored in the KNIME node was identical to the tested script.

### What the features showed
At similar speeds the 1x amplitude increased with the unbalance level. The median `Vibration_1_amp_1x`
in the 1300-1600 RPM band was:

| Level | 0E | 1E | 2E | 3E | 4E |
|---|---|---|---|---|---|
| Median 1x amplitude | 0.0015 | 0.0016 | 0.0030 | 0.0061 | 0.0138 |

The severe unbalance (4E) therefore produced about nine times the 1x amplitude of the healthy shaft.
The slight unbalance (1E) was almost indistinguishable from the healthy shaft in this feature. Within
the healthy file the RMS also rose with speed (median `Vibration_1_rms` of 0.0017, 0.0052 and 0.0092 in
the bands 1000-1300, 1300-1600 and 1600-2000 RPM), which confirmed that the speed had to be taken into
account when judging whether a window was abnormal. `Vibration_2` showed much smaller 1x amplitudes
than `Vibration_1` and `Vibration_3`.

---

## (c) Severity model (KNIME workflow `03_model_training`)

### Workflow
A Random Forest classifier that predicted the unbalance level (0-4) of each 2-second window was trained
in KNIME in the workflow `03_model_training`:
1. **Five CSV Readers** read `features_level_0.csv` to `features_level_4.csv`.
2. **Five Constant Value Column nodes** added the label column `level` (string "0" to "4").
3. **Concatenate** stacked the five tables into one table of 4,184 windows.
4. **Math Formula** computed the block number
   `floor($window_id$ / 15) - 3 * floor($window_id$ / 45)`. This divided each recording into 30-second
   blocks (15 windows of 2 seconds) and numbered them 0, 1, 2, 0, 1, 2, ...
5. **Row Splitter** sent every window of block 2 to the test set and all other windows to the training
   set.
6. **Random Forest Learner** was trained on the training set with 100 trees, a fixed random seed, the
   information gain ratio as split criterion, and a random subset of features at each split (square
   root of the number of features). The features used were `rpm_mean`, the RMS, the 1x amplitude, the
   2x amplitude and the periodicity of each of the three threads (13 features in total).
7. **Random Forest Predictor** predicted the level of each test window.
8. **Scorer** compared the predicted with the true level. Two CSV Writers saved the confusion matrix
   and the accuracy statistics, and a **Model Writer** saved the trained model
   (`severity_rf_model.zip`), which is used by the analysis workflow `02_analysis_engine`.

### Block-wise split
A random split was not used because neighbouring 2-second windows are almost identical: a random split
would have placed near-copies of the same moment in both the training and the test set and overstated
the accuracy. Holding out every third 30-second block instead kept test windows away from most of
their neighbours. Because the speed ramped up during each recording, the held-out blocks also covered
the whole speed range. The split gave 2,834 training windows and 1,350 test windows, exactly 270 test
windows per level.

### Results
The model reached a test accuracy of **0.976** and a Cohen's kappa of **0.970** on the 1,350 test
windows. Kappa corrects the accuracy for agreement expected by chance; with five balanced classes,
chance agreement is about 0.20, so a kappa of 0.970 showed that the result was far from chance.

Confusion matrix (rows: true level, columns: predicted level):

| True \ Predicted | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 0 | **269** | 1 | 0 | 0 | 0 |
| 1 | 0 | **267** | 3 | 0 | 0 |
| 2 | 0 | 21 | **248** | 0 | 1 |
| 3 | 0 | 0 | 5 | **264** | 1 |
| 4 | 0 | 0 | 0 | 0 | **270** |

| Level | Recall | Precision | F-measure |
|---|---|---|---|
| 0 (none) | 0.996 | 1.000 | 0.998 |
| 1 (slight) | 0.989 | 0.924 | 0.955 |
| 2 (moderate) | 0.919 | 0.969 | 0.943 |
| 3 (high) | 0.978 | 1.000 | 0.989 |
| 4 (severe) | 1.000 | 0.993 | 0.996 |

### Interpretation
- **Healthy and severe were almost perfect.** Only one of 270 healthy windows was predicted as
  unbalanced (as level 1), and all 270 severe windows were recognised. For maintenance, this means
  very few false alarms on a healthy shaft and no missed severe unbalance.
- **Level 2 was the hardest level.** Its recall was 0.919: 21 of its 270 test windows were predicted as
  level 1, and one as level 4. As a result, level 1 had the lowest precision (0.924), because 21 of the
  289 windows predicted as level 1 were in fact level 2.
- **Errors were small.** All errors but one confused neighbouring levels (mostly 1 and 2, or 2 and 3). Only
  one healthy window was mistaken for an unbalanced one, and no unbalanced window was predicted as
  healthy.
- **The model used more than the 1x peak.** The 1x amplitude of level 1 was close to that of the
  healthy shaft, yet level 1 was separated from level 0 (267 of 270 correct). This indicated that the
  model also drew on the RMS and the other features, not only on the 1x peak.
- **Only one error skipped a level:** a level 2 window was predicted as level 4.
- **Limitations:**
  - The results came from one laboratory rig, with unbalance as the only fault type.
  - Neighbouring windows across a block boundary could still be similar, so the test accuracy may be
    slightly optimistic.
  - The workflow guide had listed ten features without the periodicity columns. The trained model used
    all 13, and the reported results refer to this 13-feature model.


## (d) Report figures (from the final college runs, 9 Dec 2026)

**Figure: Speed states (`results/figures/speed_states.png`).** KNIME's k-Means split the healthy file 0E into three
speed states with centres at 1189, 1473 and 1778 rpm (from `states.csv`), and the left panel shows that every
window's mean speed falls clearly into one of them. The right panel shows that all five files have nearly the same
number of windows in each state (about 265, 278 and 296), so the files can be compared state by state, and
a higher anomaly rate in 3E or 4E cannot come from the machine simply running at a different speed.

**Figure: Spectrum 0E vs 4E (`results/figures/spectrum_0E_vs_4E.png`).** One 2-second window from 0E and one from
4E at the same speed (1769 rpm, so 1x = 29.5 Hz) were transformed with the same `amplitude_spectrum()` function
that KNIME uses, and the only clear peak in both is at the 1x rotation frequency. The 1x amplitude of Vibration_1 is
0.0072 in 4E against 0.0014 in 0E (about 5 times larger), which is the unbalance signature our FFT features measure;
these two values equal the `Vibration_1_amp_1x` values KNIME stored for the same windows.

**Figure: Confusion matrix (`results/figures/confusion_matrix.png`).** On the 1,350 held-out test windows (270 per
level) the KNIME Random Forest classified 1,318 correctly (accuracy 0.976, Cohen's kappa 0.970), and its largest
confusion was 21 moderate (level 2) windows predicted as slight (level 1).
