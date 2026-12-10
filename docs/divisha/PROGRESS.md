# Divisha: progress tracker

Branch: `divisha-features-model` · Machine: college desktop · Role: data, FFT, model, heavy runs

Tick each box (`[ ]` -> `[x]`) and commit after every phase, so the commit history shows the work step by step.

| Phase | What | Marks it earns | Done |
|---|---|---|---|
| 0 | Install Git, Python 3.11, KNIME + Python extension; clone; branch; venv; dataset in `data/raw/` | - | [x] |
| 1 | Coding agent + Superpowers; brainstorming spec + writing-plans plan committed | C (explainable process), E | [x] |
| 2 | `tests/test_fft_features.py` written test-first, all passing | C (proof the FFT is correct), E | [x] |
| 3 | KNIME `01_feature_engine` built on the real 3E/0E files (no sample files on this PC); labels still missing on the nodes inside the component (review M-1) | A (engine), C | [x] |
| 4 | Data understanding notes (`docs/divisha/data_notes.md`: sizes, rows, windows, RPM ranges, data glitches, RF result) | **B (dataset)** | [x] |
| 5 | `01` run on the five real files (by hand in the KNIME window: 836 / 838 / 835 / 837 / 838 windows x 15 columns) | A, D | [x] |
| 6 | KNIME `03_model_training` built and run; accuracy recorded (test accuracy 0.976, Cohen's kappa 0.970) | A, D | [x] |
| 7 | `python main.py share` + push `shared/` (commit c87f8f0); team told | (unblocks Archit and Sana) | [x] |
| 8 | `.knwf` exports (done, 19e6e2d), screenshots (**to do**), verification + code review saved (done, `docs/superpowers/reviews/`) | C | [ ] |
| 9 | Final full runs (after Archit's hand-over), `results/final_runs/` pushed | D | [ ] |
| 10 | Report sections: Dataset, Windowing and FFT, Severity model (`docs/divisha/report_sections.md`) | B, C | [x] |
| 11 | Viva practice: FFT line by line (`docs/04_FFT_EXPLAINED.md`; one-page notes in `docs/divisha/viva_notes.md`) | **E** | [ ] |

## Hand-over messages (send in the team chat)
- [ ] "shared/ is pushed" (after phase 7)
- [ ] "final runs pushed" (after phase 9)

## Problems met and how they were fixed
(Write them here as they happen: useful for the report's limitations and for the viva.)

- **2026-12-07: KNIME batch mode stalled at start-up (not fixed yet).**
  Running workflow 01 in batch mode (the command in `src/knime_runner.py`, `knime.exe -application
  org.knime.product.KNIME_BATCH_APPLICATION -workflowDir=... -data=knime_io\batch_workspace`) on 0E
  started at 15:17:52 and by 15:39 had used only 14 s of CPU in total (0 s in the last 5 s), about 0.2 GB
  of memory, had not created `knime_io\batch_workspace` and wrote no batch log. The KNIME window was
  open at the same time. Cause not yet investigated (to do with systematic-debugging; first step: run the
  batch command by hand and capture its console output).
  Workaround used (manual mode): for each k = 0..4, `data/raw/<k>E.csv` was copied to
  `knime_io/current_input.csv` (0E stayed as `current_baseline.csv`), workflow 01 was executed in the
  KNIME window (Execute all), and `knime_io/features_input.csv` was copied to `features_level_<k>.csv`.
  Workflow 03 was then executed in the window, and the report was written with `_write_model_report`.
  Results are the same as batch mode would give; only the automation (`KNIME_MODE=batch`) is affected.
  Until fixed, `KNIME_MODE=manual` is the fallback for runs on this PC.

- **2026-12-07: Random Forest trained on 13 features, not the 10 in docs/13 §13.2 (open).**
  The Learner also includes the three `Vibration_k_periodicity` columns ("Enforce exclusion" filter).
  Found by the code review (I-1). Accuracy 0.976 / kappa 0.970 belong to the 13-feature model; the
  report describes it that way. Decision pending: keep 13 (documented) or re-train with the 10.
- **2026-12-07: data glitches in the raw files.** Speed of -240,000,000 RPM for 1 s in every file
  (inside the start-up skip, removed); incomplete last row in 1E (in the dropped last window); speed
  stuck at 3015.1 RPM for 1 s in 2E (window 618, its 1x feature is wrong; 1 of 4,184 windows, kept as
  a limitation). Details in `data_notes.md`.
- **2026-12-07: GroupBy count column name.** KNIME 5.12 names it `Count*(Measured_RPM)`, not
  `Count(Measured_RPM)` as in docs/13; the Column Renamer was set up for the real name.
