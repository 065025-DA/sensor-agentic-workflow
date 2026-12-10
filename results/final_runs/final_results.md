# Final runs on the college PC (9 December 2026)

All five evaluation files were run on Divisha's college Windows PC with
`python main.py batch --reuse-features --knime-mode manual`. The batch stopped after 2E,
so 3E and 4E were run individually with the same settings. This table combines the five good runs.

**Run labels (identical for all five runs):** crewAI: llama3.2 ON (all 5 agents per run wrote crewAI text) ·
Jev: rule fallback (`nimble` not installed, fallback reason `probe_http_error`) · KNIME: manual
(workflow 02 executed in the KNIME window; features and Random Forest model from `shared/`).

| File | True level | Run folder | Methods (sensor 1, 2, 3) | Operating state | Windows | Windows flagged | RF median level | Unbalance score* | Severity | Action |
|---|---|---|---|---|---:|---:|---:|---:|---|---|
| 0E.csv | 0 (none) | `0E_2026-12-09_09-35-46` | FFT, FFT, FFT | high_speed | 836 | 0.0% | 0 | 0.000 | none | **NORMAL** |
| 1E.csv | 1 (slight) | `1E_2026-12-09_09-41-57` | FFT, FFT, FFT | high_speed | 838 | 1.1% | 1 | 0.021 | slight | **NORMAL** |
| 2E.csv | 2 (moderate) | `2E_2026-12-09_22-15-12` | FFT, FFT, FFT | high_speed | 835 | 46.3% | 2 | 0.927 | moderate | **WATCH** |
| 3E.csv | 3 (high) | `3E_2026-12-09_22-23-11` | FFT, FFT, FFT | high_speed | 837 | 80.3% | 3 | 1.000 | high | **CRITICAL** |
| 4E.csv | 4 (severe) | `4E_2026-12-09_22-27-37` | FFT, FFT, FFT | high_speed | 838 | 93.8% | 4 | 1.000 | severe | **CRITICAL** |

\* With Jev unavailable, the field `p_unbalanced` is the documented heuristic score
`min(1, share of flagged windows / 0.5)`, not a model probability. The run summaries label it
"Heuristic unbalance score". Severity comes from the median KNIME Random Forest prediction.

**Result:** the actions follow the expected pattern (0E and 1E NORMAL, 2E WATCH, 3E and 4E CRITICAL),
and the Random Forest median level equals the true level for all five files.

**Provenance checks (from each run's `decision.json` and `01_data_inspector.md`):**
- Input feature SHA-256 values equal `shared/features_level_0..4.csv`; the baseline is `features_level_0.csv` in every run.
- Model SHA-256 `78da7570…659e13` equals `shared/severity_rf_model.zip` in every run.
- `jev_enabled: false`, `jev_used: false`; every strategy choice and health decision has `source: "rule"`.
- Each folder contains the five agent logs, `00_run_summary.md`, `decision.json`, `control.csv`,
  `window_results.csv` and both plots; 2E, 3E and 4E also contain the maintenance ticket.

**Not used as results:** `runs/2026-12-09_09-14-48`, `09-24-57`, `22-18-44` and `22-21-35` are failed
attempts (Enter was pressed before KNIME had written its outputs); they stop after agent 1 or 2 and have no decision.
