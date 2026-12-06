# Severity model report (Random Forest)

- Training windows: 450 (two of every three 30-second blocks)
- Test windows: 150 (every third 30-second block)
- **Test accuracy: 0.76**

## Confusion matrix (rows = true level, columns = predicted level)

| true \ pred | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 0 | 30 | 0 | 0 | 0 | 0 |
| 1 | 0 | 25 | 5 | 0 | 0 |
| 2 | 0 | 7 | 15 | 8 | 0 |
| 3 | 0 | 2 | 14 | 14 | 0 |
| 4 | 0 | 0 | 0 | 0 | 30 |

## Most important features

- Vibration_1_amp_1x: 0.222
- Vibration_2_amp_1x: 0.187
- Vibration_3_amp_1x: 0.147
- Vibration_1_rms: 0.092
- rpm_mean: 0.09
- Vibration_2_rms: 0.071
- Vibration_1_amp_2x: 0.066
- Vibration_3_rms: 0.062

## Full classification report

```
              precision    recall  f1-score   support

           0       1.00      1.00      1.00        30
           1       0.74      0.83      0.78        30
           2       0.44      0.50      0.47        30
           3       0.64      0.47      0.54        30
           4       1.00      1.00      1.00        30

    accuracy                           0.76       150
   macro avg       0.76      0.76      0.76       150
weighted avg       0.76      0.76      0.76       150

```