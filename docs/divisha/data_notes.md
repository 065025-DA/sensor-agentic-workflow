# Data understanding notes (Divisha)

Real facts measured on the college PC on 2026-12-07 (raw files in `data/raw/`, features from
`shared/features_level_*.csv` made by KNIME workflow 01). This becomes the report's "Dataset" and
"Data understanding" sections.

## Source
- Kaggle: https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft
- Original: Fraunhofer IIS/EAS, https://fordatis.fraunhofer.de/handle/fordatis/151 (CC BY 4.0)
- Files used: 0E.csv (healthy) to 4E.csv (strongest unbalance); D files not used (too large, not needed)
- Columns: `V_in, Measured_RPM, Vibration_1, Vibration_2, Vibration_3`; 4096 samples per second

## Facts observed
| File | Unbalance | Size on disk | Rows (raw) | Length | Windows after 01 | RPM min | RPM max |
|---|---|---|---|---|---|---|---|
| 0E | none | 488.6 MB (488,599,914 B) | 6,893,567 | 28.05 min | 836 | 1024.4 | 1959.6 |
| 1E | slight | 490.2 MB (490,214,669 B) | 6,905,907 | 28.10 min | 838 | 1027.8 | 1963.5 |
| 2E | moderate | 489.2 MB (489,201,036 B) | 6,889,471 | 28.03 min | 835 | 1020.8 | 1959.3 * |
| 3E | high | 490.3 MB (490,297,992 B) | 6,901,759 | 28.08 min | 837 | 1020.6 | 1955.3 |
| 4E | severe | 492.6 MB (492,586,159 B) | 6,914,047 | 28.13 min | 838 | 1027.8 | 1963.8 |

- RPM min / max are taken **after** the 10-second start-up skip (the rows KNIME keeps).
  \* 2E without its one-second glitch (see below); with it the maximum reads 3015.1.
- Total: 4,184 windows of 2 seconds (836 + 838 + 835 + 837 + 838).
- Windows per file = floor((rows - 40960) / 8192) exactly, for every file: KNIME kept every complete
  2-second window and dropped only the short last one.
- Window speeds (mean RPM per window) range from about 1038 to 1963 RPM in every file, i.e. rotation
  frequencies of about 17 to 33 Hz.

## Data quality (found while checking the raw files)
| What | Where | Effect | Handled? |
|---|---|---|---|
| `Measured_RPM` = -240,000,000 for 4096 rows (1 s) | rows 8191-12286 of every file (seen in 0E, 1E, 2E, 3E, 4E) | impossible speed during start-up | **Yes**: inside the first 40960 rows, removed by the start-up Row Filter |
| one incomplete last row (`Measured_RPM` and `Vibration_3` missing) | 1E, row 6,905,906 (the last row) | missing values | **Yes**: falls in the short last window, removed by "complete windows only" (`n_samples` = 8192) |
| `Measured_RPM` stuck at 3015.1 for 4096 rows (1 s) | 2E, rows 5,107,711-5,111,806 = window 618 | that window's `rpm_mean` = 2227 (neighbours about 1460) and `rpm_std` = 788; the FFT looked for the 1x peak at the wrong frequency, so `Vibration_k_amp_1x` is about 0 there (0.000003 vs about 0.0046 next to it) | **No**: 1 of 4,184 windows (0.02 %); noted as a limitation |

The vibration columns have no other missing values in any file.

## What the features show (what the Line Plot showed)
- **How speed changed over the recording:** the speed ramps up from about 1050 to about 1920 RPM and
  then starts again from about 1220 RPM (0E: 1048 → 1289 → 1464 → 1707 → 1923 → 1221 → 1401 → 1634 →
  1893 RPM at windows 0, 100, ..., 800). Every file covers the whole speed range, so every speed is
  seen at every unbalance level.
- **Was the 1x amplitude higher in 4E than in 0E at similar speeds?** Yes, clearly. Median
  `Vibration_1_amp_1x` per speed band:

| Speed band (RPM) | 0E | 1E | 2E | 3E | 4E |
|---|---|---|---|---|---|
| 1000-1300 | 0.0002 | 0.0002 | 0.0003 | 0.0006 | 0.0010 |
| 1300-1600 | 0.0015 | 0.0016 | 0.0030 | 0.0061 | 0.0138 |
| 1600-2000 | 0.0015 | 0.0014 | 0.0026 | 0.0041 | 0.0080 |

  - From 2E upwards the 1x peak grows with the unbalance (4E is about 9x 0E at 1300-1600 RPM).
  - 1E is almost the same as 0E in the 1x peak: the slight unbalance is hard to see there.
  - Within one file the 1x peak and the RMS also change with speed (0E RMS: 0.0017 → 0.0052 → 0.0092
    from low to high speed), which is why the speed states matter: a fast healthy window can look like
    a slow faulty one.
  - `Vibration_2` has much smaller 1x peaks than sensors 1 and 3 (e.g. 4E at 1300-1600 RPM: 0.0018
    vs 0.0138 and 0.0139).

## Why this dataset fits the brief (criterion B)
- three vibration threads + RPM
- speed changes = different healthy states, not anomalies (about 1020 to 1960 RPM in every file)
- five labelled unbalance levels = anomalies we can check against the truth
- 4096 Hz sampling: FFT works cleanly (rotation is only 17-33 Hz; the FFT sees up to 2048 Hz, in 0.5 Hz steps)

## Random Forest result (KNIME workflow 03, `shared/model_accuracy.csv`)
- Test accuracy: **0.976**; Cohen's kappa: **0.970** (1350 test windows: every third 30-second block)
- Hardest level to predict: **level 2** (recall 0.919: 248 of 270 test windows right), mostly confused
  with **level 1** (21 windows predicted as 1, 1 as 4). Level 1 itself gets 22 false positives, all from
  level 2 (21) and level 0 (1).
- Easiest: level 4 (270 / 270 right) and level 0 (269 / 270).
