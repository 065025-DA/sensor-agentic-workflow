# Validation — Archit

## Executed KNIME 02 and control-switch experiment (7 Dec 2026)

Archit exported the locally executed 24-node workflow (26 connections), using KNIME 5.12.1. Archive SHA-256: 0c4b7753107ef982122829945d8cbc84a7cac2e1d2084093d39ef55d803c952a. Its original control.csv path has been restored. The archive records EXECUTED; this check does not constitute a new run.

Corrected k-means uses rpm_mean only, three clusters and a static seed. Healthy centres: cluster_0 = 1188.581539, cluster_1 = 1473.100155, cluster_2 = 1777.670235 RPM. All 837 input windows matched their nearest centre. The 19-column output has no missing values or duplicate window IDs.

| Sensor | All FFT flags | Sensor 1 RMS, others FFT flags |
|---|---:|---:|
| 1 | 607 | 184 |
| 2 | 408 | 408 |
| 3 | 598 | 598 |
| Any sensor | 672 | 696 |

529 Sensor 1 flags changed; all other columns were identical. Both outputs have zero mismatches against their respective z > 3 control rules. Both predict high severity (level 3) for 831 windows, moderate for 5 and severe for 1. This is agreement on 3E, not independent model accuracy. Switching the CSV demonstrates the control mechanism, not a live Jev decision.

## Remaining final checks
- Import the archive and configure all reader/writer paths on the college PC. The Mac paths are not portable.
- Run the five-level batch with actual KNIME, verify the model availability and preserve the five agent logs for each file.
- Verify 0E NORMAL and 3E/4E WATCH or CRITICAL; record actual probabilities, severity and decision source. No final batch outcomes are claimed yet.
- Save screenshots and real Superpowers execution/review evidence. Do not substitute simulated outputs.
