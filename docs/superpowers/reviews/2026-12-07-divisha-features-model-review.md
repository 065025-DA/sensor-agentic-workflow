# Code review: Divisha's part

- Date: 2026-12-07 · Branch `divisha-features-model` · Range `a89b0a0..19e6e2d`, plus all of
  `knime/scripts/fft_features.py`
- Skill: superpowers:requesting-code-review (independent reviewer agent, read-only), then
  superpowers:receiving-code-review for the responses below.
- Scope: FFT script, FFT tests, spec and plan, `shared/`, both `.knwf` exports (node settings checked
  against `docs/13_KNIME_BUILD_GUIDE.md` §13.1-13.2).
- Reviewer's verdict: **Ready to merge with fixes.** No critical issues; one important issue.

## What the reviewer confirmed
- The script inside both "Python Script" nodes of `01_feature_engine.knwf` is byte-identical to
  `knime/scripts/fft_features.py`, so the code that was tested is the code that ran in KNIME.
- Workflow 01 matches §13.1 node for node:
  - Row Filter keeps rows with row number > 40960.
  - Math Formula computes `floor($$ROWINDEX$$ / 8192)` with Convert to Int.
  - GroupBy computes mean, std and count of RPM and std of each vibration column.
  - Row Filter keeps windows with `n_samples` = 8192.
  - The Python Script node is fed from Math Formula.
  - The Joiner is an inner join on `window_id`.
  - The final Column Filter drops `n_samples`.
  - Paths point to the project `knime_io` folder, and the writers overwrite.
  - KNIME names the count column `Count*(Measured_RPM)`, not `Count(Measured_RPM)` as the guide says; the Column Renamer was set up for the real name.
- Workflow 03 matches §13.2 except for the feature list (see I-1):
  - level values "0".."4", 5-input Concatenate, exact block formula;
  - Row Splitter on block = 2, with test going to the Predictor;
  - 100 trees with a fixed seed;
  - Scorer outputs written to the two CSV files, and Model Writer writing the model.
- The `shared/` feature files match what `simulate_knime.FEATURE_COLS` and `strategy.thread_evidence`
  expect:
  - 15 columns, integer `window_id`, no missing values;
  - 836 / 838 / 835 / 837 / 838 rows;
  - 270 test windows per level.
- The FFT functions are correct. The tests cover every Review Focus item in the plan, and the
  mutation check shows they catch real errors.
- `python -m pytest`: 11 passed.

## Findings and responses

| # | Severity | Finding | Response | Status |
|---|---|---|---|---|
| I-1 | Important | The Random Forest Learner (`03_model_training`, node #14) uses **13 features**, not the 10 in §13.2: the three `Vibration_k_periodicity` columns are also included, and the filter is "Enforce exclusion", so any new column would enter the model silently. Accuracy 0.976 / kappa 0.970 belong to this 13-feature model. | Verified independently in the `.knwf` (`included_names` has 13 entries). Two valid fixes: (a) exclude the periodicity columns, switch to "Enforce inclusion", re-run 03 and re-share; or (b) keep the 13 features as a documented choice and switch to "Enforce inclusion". Both need the KNIME window, and the choice is Divisha's. Until then, the report sections describe the model **as it was actually built** (13 features). | **Open: Divisha decides** |
| M-1 | Minor | The nine nodes inside "Window Features", the five Constant Value Column nodes and Concatenate in 03 have no labels; reader #1 in 03 is labelled "Level 0 (healthy" (missing `)`). | Correct. Labels can only be added in the KNIME window; then both `.knwf` files need re-exporting. Best done together with I-1, before the screenshots. | Open: KNIME window |
| M-2 | Minor | `docs/divisha/PROGRESS.md` had a backspace byte in place of `\b` in `knime_io\batch_workspace` (two places). | Correct (introduced when the note was written). Replaced with the right path; no control characters remain. | **Fixed** |
| M-3 | Minor | The header of `fft_features.py` says the flow variables come from `control.csv`; workflow 01 has no such node and uses the defaults 4096 / 8192. Line 69 says "run once per window" for `main()`, which loops over the windows. | Correct, comments only. **Deferred on purpose:** at the moment the script in git is byte-identical to the one in KNIME (a strong point for the viva). Changing it means pasting the new version into both Python Script nodes and re-running 01, so it belongs with the KNIME work for I-1 / M-1. | Deferred |
| M-4 | Minor | `main()` fails with `KeyError: 'window_id'` instead of a clear message if no window is complete (input shorter than 10 s + 2 s). | Correct, but it cannot happen with the five real files (835-838 windows each). Same reason as M-3: fix it together with the next re-paste into KNIME, test-first (it needs the window loop moved into a small testable function). | Deferred |
| M-5 | Minor | `test_amplitude_at_picks_tallest_peak_in_band` put the tallest peak on the target bin, so a "nearest bin" implementation would also pass. | Correct; verified: with a nearest-bin `amplitude_at`, the old test passed. The test now uses 0.3 at 25 Hz (the target) and 1.0 at 26 Hz. RED: the nearest-bin version fails (0.300 instead of 1.0). GREEN: the real code passes. `fft_features.py` is unchanged. | **Fixed** |
| M-6 | Minor | `severity_model_report.md` (written by `main.py:_write_model_report`) shows no kappa and no feature list. | Correct, but `main.py` is shared code outside Divisha's files. Kappa and the feature list are given in `docs/divisha/data_notes.md` and `report_sections.md`. Suggest it to the team. | Not changed (team file) |
| M-7 | Minor | `docs/13_KNIME_BUILD_GUIDE.md:80` says `Count(Measured_RPM)`; KNIME names it `Count*(Measured_RPM)`. | Correct. docs/13 is a shared team document (merge-conflict risk on other branches); tell Archit and Sana instead. | Not changed (team file) |

## Set aside by the reviewer (and ruling)
- **Math Formula settings say `append_column=false`:** KNIME's internal naming; the columns really are appended. Agreed, no action.
- **Batch-mode stall, screenshots, final runs:** known and deferred. Agreed.
- **`periodicity` for f_rot ≤ 1 Hz:** impossible here (window speeds are at least about 1038 RPM). Agreed.
- **Leakage at 30-second block edges:** comes from the §13.2 design. Agreed; mentioned as a limitation in the report.
- **Absolute paths inside the `.knwf` files:** expected (the guide says to use your own path). Agreed.
- **No unit test for `main()`:** it would need a fake `knio`. Agreed for now; see M-4.
- **Strategy thresholds:** with the real evidence (median periodicity about 0.0005-0.6, |corr(RMS, RPM)| 0.59-0.99), `strategy.py` would choose FFT for every thread. This is Archit's area; **pass it to him.**

## Found separately while writing the data notes (not in the review)
- **2E, window 618:** `Measured_RPM` reads a constant 3015.1 for 4096 rows (raw rows 5,107,711-5,111,806).
  - `rpm_mean` is 2227 and `rpm_std` 788.
  - The FFT therefore looked for the 1x peak at the wrong frequency: `Vibration_1_amp_1x` = 0.000003, against about 0.0046 in the neighbouring windows.
  - This affects 1 of 4,184 windows (0.02 %).
  - Possible fix: use the median RPM per window in `main()`, done together with M-3 / M-4. For now it is recorded as a limitation in `docs/divisha/data_notes.md`.
