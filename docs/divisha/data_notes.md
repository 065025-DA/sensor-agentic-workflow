# Data understanding notes (Divisha)

Fill in while working; this becomes the report's "Dataset" and "Data understanding" sections.

## Source
- Kaggle: https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft
- Original: Fraunhofer IIS/EAS, https://fordatis.fraunhofer.de/handle/fordatis/151 (CC BY 4.0)
- Files used: 0E.csv (healthy) to 4E.csv (strongest unbalance); D files not used (too large, not needed)

## Facts observed (fill in)
| File | Size on disk | Rows (KNIME) | Windows after 01 | RPM min | RPM max |
|---|---|---|---|---|---|
| 0E | | | | | |
| 1E | | | | | |
| 2E | | | | | |
| 3E | | | | | |
| 4E | | | | | |

## What the Line Plot showed
- How speed changed over the recording:
- Was the 1x amplitude higher in 4E than in 0E at similar speeds?

## Why this dataset fits the brief (criterion B)
- three vibration threads + RPM
- speed changes = different healthy states, not anomalies
- five labelled unbalance levels = anomalies we can check against the truth
- 4096 Hz sampling: FFT works cleanly (rotation is only 17-32 Hz)

## Random Forest result
- Test accuracy:
- Hardest level to predict (from the confusion matrix):
