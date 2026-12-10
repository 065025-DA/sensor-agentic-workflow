# Cross-check: KNIME features vs the Python reference

Owner: Sana. Made with `python -m tools.cross_check` (tested in `tests/test_cross_check.py`).

The first 5 windows of `0E.csv` were computed twice: by KNIME workflow 01 (`shared/features_level_0.csv`, made by Divisha) and by the independent Python code in `reference_python/`. Both skip the 10-second start-up and use 2-second windows (8192 readings).

| window | feature | KNIME | Python | abs. difference | difference % |
|---|---|---|---|---|---|
| 0 | Vibration_1_rms | 0.00627416 | 0.00627378 | 3.8e-07 | 0.0061 |
| 0 | Vibration_1_amp_1x | 0.000164109 | 0.000164109 | 0 | 0.0000 |
| 0 | Vibration_2_rms | 0.0127984 | 0.0127976 | 7.8e-07 | 0.0061 |
| 0 | Vibration_2_amp_1x | 0.0001203 | 0.0001203 | 8.1e-20 | 0.0000 |
| 0 | Vibration_3_rms | 0.0081285 | 0.00812801 | 5e-07 | 0.0061 |
| 0 | Vibration_3_amp_1x | 0.000184031 | 0.000184031 | 2.7e-20 | 0.0000 |
| 0 | rpm_mean | 1048.25 | 1048.25 | 3.2e-12 | 0.0000 |
| 1 | Vibration_1_rms | 0.00280951 | 0.00280934 | 1.7e-07 | 0.0061 |
| 1 | Vibration_1_amp_1x | 0.000157187 | 0.000157187 | 0 | 0.0000 |
| 1 | Vibration_2_rms | 0.00531523 | 0.00531491 | 3.2e-07 | 0.0061 |
| 1 | Vibration_2_amp_1x | 0.000120266 | 0.000120266 | 1.4e-20 | 0.0000 |
| 1 | Vibration_3_rms | 0.00340223 | 0.00340203 | 2.1e-07 | 0.0061 |
| 1 | Vibration_3_amp_1x | 0.000177754 | 0.000177754 | 0 | 0.0000 |
| 1 | rpm_mean | 1050.03 | 1050.03 | 2.3e-12 | 0.0000 |
| 2 | Vibration_1_rms | 0.00157885 | 0.00157876 | 9.6e-08 | 0.0061 |
| 2 | Vibration_1_amp_1x | 0.000157132 | 0.000157132 | 0 | 0.0000 |
| 2 | Vibration_2_rms | 0.00249103 | 0.00249088 | 1.5e-07 | 0.0061 |
| 2 | Vibration_2_amp_1x | 0.000120187 | 0.000120187 | 1.4e-20 | 0.0000 |
| 2 | Vibration_3_rms | 0.00162273 | 0.00162263 | 9.9e-08 | 0.0061 |
| 2 | Vibration_3_amp_1x | 0.000173398 | 0.000173398 | 0 | 0.0000 |
| 2 | rpm_mean | 1067.56 | 1067.56 | 3.6e-12 | 0.0000 |
| 3 | Vibration_1_rms | 0.00122144 | 0.00122136 | 7.5e-08 | 0.0061 |
| 3 | Vibration_1_amp_1x | 0.000155747 | 0.000155747 | 0 | 0.0000 |
| 3 | Vibration_2_rms | 0.00152269 | 0.0015226 | 9.3e-08 | 0.0061 |
| 3 | Vibration_2_amp_1x | 0.000120818 | 0.000120818 | 0 | 0.0000 |
| 3 | Vibration_3_rms | 0.000988098 | 0.000988037 | 6e-08 | 0.0061 |
| 3 | Vibration_3_amp_1x | 0.00017753 | 0.00017753 | 0 | 0.0000 |
| 3 | rpm_mean | 1043.73 | 1043.73 | 2.3e-13 | 0.0000 |
| 4 | Vibration_1_rms | 0.00105043 | 0.00105036 | 6.4e-08 | 0.0061 |
| 4 | Vibration_1_amp_1x | 0.000158786 | 0.000158786 | 0 | 0.0000 |
| 4 | Vibration_2_rms | 0.00117093 | 0.00117086 | 7.1e-08 | 0.0061 |
| 4 | Vibration_2_amp_1x | 0.0001192 | 0.0001192 | 1.4e-20 | 0.0000 |
| 4 | Vibration_3_rms | 0.000746386 | 0.00074634 | 4.6e-08 | 0.0061 |
| 4 | Vibration_3_amp_1x | 0.000176698 | 0.000176698 | 0 | 0.0000 |
| 4 | rpm_mean | 1044.62 | 1044.62 | 1.1e-12 | 0.0000 |

**Largest difference: 0.0061 %.**

Expected small differences: KNIME's GroupBy uses the *sample* standard deviation (divides by n-1), the Python RMS divides by n, a relative difference of about 0.006 % for 8192 readings. Small differences in the FFT peak search may also appear.
