# Strategy justification — Archit

The healthy baseline `shared/features_level_0.csv` (blob c752dc323edeb952c005019893cd069cff767d79) contains 836 windows. The strategy recommends FFT if median periodicity >= 0.20 or absolute Pearson RPM–RMS correlation >= 0.50.

| Sensor | Median periodicity | RPM–RMS correlation | Rule |
|---|---:|---:|---|
| Vibration_1 | 0.016 | 0.983 | FFT |
| Vibration_2 | 0.002 | 0.968 | FFT |
| Vibration_3 | 0.109 | 0.924 | FFT |

All sensors qualify due to speed dependence, not periodicity. Shaft unbalance produces a once-per-turn component, so FFT's 1x amplitude is physically relevant. Do not change thresholds just to force mixed decisions. Final live Jev choices remain to be verified.

## Independent held-out feature comparison
Fit three 1D k-means speed states to 566 healthy training windows (initial centres 1100, 1500, 1900 RPM), assign nearest centre, compute sample standard deviation per state and flag positive z > 3. Hold out every third 30-second block (floor(window_id/15) modulo 3 == 2), 270 windows per level. Final centres 1177.761, 1464.322, 1775.829 RPM. Percentage flagged, RMS / FFT:

| True level | Sensor 1 | Sensor 2 | Sensor 3 |
|---|---:|---:|---:|
| 0 | 0 / 1.85 | 0 / 0 | 0 / 1.85 |
| 1 | 5.19 / 1.85 | 13.70 / 0 | 0 / 1.48 |
| 2 | 0 / 55.56 | 5.93 / 4.07 | 18.15 / 49.26 |
| 3 | 27.04 / 78.15 | 12.96 / 52.59 | 30 / 74.07 |
| 4 | 100 / 87.78 | 100 / 84.07 | 68.89 / 87.04 |

FFT flags more high-severity windows for all three sensors, but RMS performs better in some slight and severe cases. State conditioning already mitigates speed dependence. Retain the initial rule. This is an independent calculation on real features, not a KNIME execution or live Jev result. Rates are not calibrated probabilities, and held-out blocks are from the same recordings rather than independent machines. Verify final KNIME and Jev outputs separately.
