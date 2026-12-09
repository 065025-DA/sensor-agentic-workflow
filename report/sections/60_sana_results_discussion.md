## 7.1 Method comparison: z-score vs FFT

The share of windows flagged by each method was compared for every unbalance level. A window counted as flagged when
any of the three sensors had z > 3 in the speed state of that window.

| File | True level | z-score anomaly rate | FFT anomaly rate | P(unbalanced) | Severity | Action |
|---|---|---|---|---|---|---|
| 0E | 0 (none) | [PENDING] | [PENDING] | [PENDING] | [PENDING] | [PENDING] |
| 1E | 1 (slight) | [PENDING] | [PENDING] | [PENDING] | [PENDING] | [PENDING] |
| 2E | 2 (moderate) | [PENDING] | [PENDING] | [PENDING] | [PENDING] | [PENDING] |
| 3E | 3 (high) | [PENDING] | [PENDING] | [PENDING] | [PENDING] | [PENDING] |
| 4E | 4 (severe) | [PENDING] | [PENDING] | [PENDING] | [PENDING] | [PENDING] |

[PENDING: values from the final runs `results/final_runs/` — Divisha; then re-run `python -m tools.make_results`, which fills `results/results_table.xlsx` and both charts — Sana]

![Share of windows flagged by each method, by unbalance level](results/charts/anomaly_rate_by_level.png){width=85%}

Until the final runs became available, the effect of the method choice was shown with **Archit's validation run**
(`results/archit_validation_summary.csv`, `docs/validation.md`). KNIME workflow 02 was executed twice on the same
837 windows of 3E: once with FFT selected for all three sensors, and once with only sensor 1 switched to the z-score of
the RMS through `control.csv`. These numbers came from one file (3E, high unbalance) and from a manual KNIME
execution, not from the final agentic runs.

| Sensor | Windows flagged, all sensors FFT | Windows flagged, sensor 1 switched to z-score |
|---|---:|---:|
| Sensor 1 | 607 (72.5 %) | 184 (22.0 %) |
| Sensor 2 | 408 (48.7 %) | 408 (48.7 %) |
| Sensor 3 | 598 (71.4 %) | 598 (71.4 %) |
| Any sensor | 672 (80.3 %) | 696 (83.2 %) |

![Archit's validation run on 3E: windows flagged with FFT and with sensor 1 switched to the z-score](results/charts/validation_3E_fft_vs_zscore.png){width=85%}

On the high-unbalance file, the FFT 1x feature flagged 72.5 % of sensor 1's windows against 22.0 % for the RMS
z-score, so the FFT was far more sensitive on that sensor; sensors 2 and 3, whose method was not changed, gave
identical flags in both runs, which confirmed that the agent's choice in `control.csv` was the only thing that changed
KNIME's result. The share of windows flagged by any sensor rose slightly (80.3 % to 83.2 %), because the z-score
flagged some windows on sensor 1 that no sensor flagged under the FFT setting.

An independent calculation on the real KNIME features, made before the final runs (Archit,
`docs/strategy_justification.md`), already compared the two methods on held-out 30-second blocks (270 windows per
level, percentage of windows flagged, RMS z-score / FFT 1x z-score):

| True level | Sensor 1 | Sensor 2 | Sensor 3 |
|---:|---:|---:|---:|
| 0 | 0 / 1.85 | 0 / 0 | 0 / 1.85 |
| 1 | 5.19 / 1.85 | 13.70 / 0 | 0 / 1.48 |
| 2 | 0 / 55.56 | 5.93 / 4.07 | 18.15 / 49.26 |
| 3 | 27.04 / 78.15 | 12.96 / 52.59 | 30 / 74.07 |
| 4 | 100 / 87.78 | 100 / 84.07 | 68.89 / 87.04 |

## 7.2 End-to-end decisions

[PENDING: paste `results/final_runs/batch_results.md` (file, true level, methods, P(unbalanced), severity, action) — Divisha]

![Action chosen vs true unbalance level](results/charts/decision_vs_true_level.png){width=85%}

## 7.3 Cross-check of KNIME's features

To check that KNIME computed the features correctly, the first five windows of 0E were computed a second time with
the independent Python code in `reference_python/` and compared with KNIME's output (`shared/features_level_0.csv`)
using `tools/cross_check.py` (`docs/cross_check.md`). The mean speed and the FFT 1x amplitudes of all three sensors
agreed to within rounding error. The RMS values differed by exactly 0.0061 % in every window. This difference was
expected: KNIME's GroupBy node computed the sample standard deviation (dividing by n − 1), whereas the Python code
divided by n, and √(8192/8191) − 1 ≈ 0.006 %. The cross-check therefore confirmed the KNIME feature engine.

