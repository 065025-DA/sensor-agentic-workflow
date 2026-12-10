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

## Final runs on the college PC — Divisha (9 Dec 2026)

Workflow 02 was imported on the college PC and all reader/writer paths were re-pointed to the repository's `knime_io` folder. The five levels were then run with real KNIME (manual mode, workflow 02 executed in the KNIME window), the real Random Forest from `shared/severity_rf_model.zip` and real crewAI agents on `ollama/llama3.2`: `python main.py batch --reuse-features --knime-mode manual`. The batch stopped after 2E, so 3E and 4E were run individually with the same settings. The five run folders are preserved in `results/final_runs/`, and the combined table is in `results/final_runs/final_results.md`.

Labels for all five runs: **crewAI: llama3.2 ON, Jev: rule fallback, KNIME: manual.**

| File | True level | Run folder | Unbalance score* | Severity (RF median) | Action | Decision source |
|---|---|---|---:|---|---|---|
| 0E.csv | 0 (none) | 2026-12-09_09-35-46 | 0.000 | none (0) | NORMAL | rule fallback (anomaly rate + KNIME Random Forest severity) |
| 1E.csv | 1 (slight) | 2026-12-09_09-41-57 | 0.021 | slight (1) | NORMAL | rule fallback (anomaly rate + KNIME Random Forest severity) |
| 2E.csv | 2 (moderate) | 2026-12-09_22-15-12 | 0.927 | moderate (2) | WATCH | rule fallback (anomaly rate + KNIME Random Forest severity) |
| 3E.csv | 3 (high) | 2026-12-09_22-23-11 | 1.000 | high (3) | CRITICAL | rule fallback (anomaly rate + KNIME Random Forest severity) |
| 4E.csv | 4 (severe) | 2026-12-09_22-27-37 | 1.000 | severe (4) | CRITICAL | rule fallback (anomaly rate + KNIME Random Forest severity) |

\* Stored as `p_unbalanced`; without Jev it is the documented heuristic `min(1, flagged share / 0.5)`, not a model probability.

The actions follow the expected pattern (0E and 1E NORMAL, 2E WATCH, 3E and 4E CRITICAL), and the Random Forest median level equals the true level for all five files. Every run records SHA-256 values that match `shared/features_level_0..4.csv` (baseline: level 0) and `shared/severity_rf_model.zip`.

**Why Jev used the rule fallback.** The college firewall blocks all outbound TCP connections from WSL (also tested with WSL's mirrored networking), so no Jev model could be downloaded into Ollama. The C: drive, which holds the WSL disk, also has only about 10 GB free, too little for an Ollama update plus `nimble` (8.87 GB). Jev decisions therefore used the documented, labelled rule fallback (`jev_enabled: false`, `jev_used: false`, `fallback_reason: probe_http_error` in every `decision.json`). Archit provides the live Jev run with `tev1:0.8b` on his laptop separately.

**Failed attempts, not used as results.** Run folders `2026-12-09_09-14-48`, `2026-12-09_09-24-57`, `2026-12-09_22-18-44` and `2026-12-09_22-21-35` stopped after agent 1 or 2 with no decision. In each case Enter was pressed before KNIME had finished writing `window_results.csv` and `states.csv`, so the pipeline correctly refused to continue.

## Remaining
- Live 3E strategy run completed; separate live health replay completed with no fallback. A single uninterrupted all-live run and live runs on the other four files were not performed.
- Archit's five Superpowers screenshots and review records are committed. Do not substitute simulated outputs.

## Live Jev comparison — 10 December 2026

Comparison reference: the five actual college PC runs above. The five baseline rows are from the college results. Archit's live 3E run on 10 December used Tev1:0.8b for all three method choices; the final health call used the labelled rule fallback. A subsequent health-only replay on the preserved 3E results succeeded using the corrected client, without rerunning KNIME or executing actions. Other live datasets were not run.

| Dataset | Rule heuristic score | Rule severity | Rule action | Live Jev probability | Live Jev severity | Live Jev action |
|---|---:|---|---|---|---|---|
| 0E | 0.000 | none | NORMAL | Not run | Not run | Not run |
| 1E | 0.021 | slight | NORMAL | Not run | Not run | Not run |
| 2E | 0.927 | moderate | WATCH | Not run | Not run | Not run |
| 3E | 1.000 | high | CRITICAL | 0.836564 (replay) | high (replay) | CRITICAL (proposed in replay) |
| 4E | 1.000 | severe | CRITICAL | Not run | Not run | Not run |

The fallback score is a heuristic, not a calibrated probability, so numerical differences are descriptive rather than probability calibration measurements. The baseline chose FFT for all three threads and its RF median severity matched each true level. For a live run, inspect all three `strategy_sources` entries and `health_source` in `decision.json`; a successful availability probe or `jev_enabled: true` alone is insufficient. Compare the actual selected methods, severity and action; document any differences or labelled fallback. The actual 3E strategy probabilities and final decision provenance are documented below.

### Actual 3E Mac run (2026-12-10_09-53-50)

Tev1:0.8b made all three strategy choices (FFT; probabilities 0.989451452107372, 0.9903751877124966, 0.9895990700721315). The control file contained fft,fft,fft at threshold 3. The uploaded run CSV independently verifies 837 windows, flags 607/408/598, 672 windows flagged on any sensor (80.2867%), zero mismatches across 2511 FFT flags, RF prediction counts 5 moderate, 831 high, 1 severe. All five explanation sources were crewAI. Final health source was rule (invalid_response), so the 1.000 score is a heuristic and not a Tev1 probability. Both runs produced high severity and CRITICAL. The model hash matched the college run; feature file hashes differed (possible platform line endings, not established), so byte identity is not claimed.

Limitations: the raw rejected health response was not retained. Ollama documents score as a probability-weighted, potentially fractional rubric level (https://ollama.com/library/tev1). The original client rejected fractional scores; a narrow compatibility fix and regression tests address that hypothesis, subsequently verified in a real replay. Some 1B crewAI explanations contradict structured facts (strategy prose says z-score although selected FFT; health prose interprets 1.00 as no unbalance). Use structured facts and decision records as authority; preserve raw logs rather than silently rewriting them. See results/jev_live_runs/2026-12-10_09-53-50/verification.md.

### Live health decision replay (10 Dec 2026, 12:41)

The original real KNIME 3E outputs were preserved. Using client commit `26bef986be97b12576ebfc97932d166ceceef2c5`, a separate live health request to Tev1:0.8b returned HTTP 200. All 30 selected Jev regression tests passed in 0.12 s (not a new full-suite result). The validated health source was `jev`, with no fallback. The model returned P(unbalanced)=0.8365642080307621 and a fractional severity score of 2.856871390399549, rounded to level 3 (high); its highest severity probability was 0.6043020790231741 for level 3. The severity distribution sums to one and its weighted mean matches the returned score. The old integer-only validator would reject this replay's response, though the original rejected response is unavailable. The proposed action was CRITICAL; no new action was executed.

The model chose medium_speed (0.4471730174635073) rather than the actual modal high_speed (0.44063759577052014); the observed counts were high 296, medium 278, low 263. This discrepancy and low choice confidence (0.12031950105930345) should be reported rather than silently corrected. The three live FFT selections and subsequent health replay agree with the college rules on strategy, high severity and CRITICAL action, but not operating state. The heuristic score and model probability are not calibration equivalents. Evidence: [raw API response](../results/jev_live_runs/20261210-124122-health-replay/raw_api_response.json), [health replay](../results/jev_live_runs/20261210-124122-health-replay/health_replay.json), [targeted test transcript](../results/jev_live_runs/20261210-124122-health-replay/pytest.txt). These are separate from the original run and do not establish a single uninterrupted all-live execution.
