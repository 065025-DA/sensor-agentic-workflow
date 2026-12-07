# Design: Divisha's part - feature engine, FFT tests, severity model, real-data runs

Date: 2026-12-07 · Owner: Divisha · Branch: `divisha-features-model` · Machine: college Windows desktop

## Intent and why
Divisha's part is the data and model side of the agentic workflow. It turns the raw 4096 Hz shaft
vibration recordings into 2-second window features (speed, RMS, FFT), trains the Random Forest that
predicts the unbalance level, and shares the real-data results. Archit (workflow 02, strategy,
agents) and Sana (actions, n8n, results) both depend on these outputs in `shared/` (team target ~1 pm).
The FFT is tested first so its correctness can be shown and explained in the viva.

## Goals
1. `tests/test_fft_features.py`, written test-first, proving `amplitude_spectrum`, `amplitude_at` and
   `periodicity` in `knime/scripts/fft_features.py` are correct.
2. KNIME `01_feature_engine`, full version, exactly as `docs/13_KNIME_BUILD_GUIDE.md` §13.1.
3. KNIME `03_model_training`, full version, exactly as §13.2.
4. `python main.py train-model` on the real `data/raw/0E..4E.csv` (01 five times, then 03), batch mode.
5. `python main.py share`, then commit and push `shared/`.
6. `.env` on this PC pointing Python at KNIME.

## Non-goals
- Workflow 02 (Archit), actions / n8n (Sana), final `batch` runs (later, after Archit's hand-over).
- Changing the FFT method or the node design in docs/13.

## Anti-goals (would be a failure even if it "works")
- Code or nodes Divisha cannot explain line by line in the viva.
- Anything pushed to `main`; anything installed (no admin, nothing system-wide).
- Running more than one KNIME job at a time or raising KNIME memory above 8 GB.
- Raw data (2.4 GB) committed to git.

## Constraints and facts found on this PC
- KNIME 5.12 portable: `D:\knime_5.12.0\knime.exe`, `-Xmx8092m` already set in `knime.ini` (about 8 GB).
- KNIME workspace `D:\knime_workspace`; workflow group **`shaft_unbalance_agentic`** (Divisha's choice).
  It already contains an empty `01_feature_engine` created today. Workflows 02 and 03 go in the same group.
- The older folder `D:\knime_workspace\sensor_project 1` (18 Nov, different design using Chunk Loop and
  the "Fast Fourier" component) is left untouched and not used.
- Project path is `C:\Users\ubuntu\Documents\sensor-agentic-workflow`, so every KNIME reader/writer uses
  `C:\Users\ubuntu\Documents\sensor-agentic-workflow\knime_io\` instead of the docs' `C:\sensor-agentic-workflow\knime_io\`.
- `.env` is git-ignored: it is configured locally only, nothing from that step is committed.
- Real files: about 490 MB each, about 7 million rows; one file per KNIME run.

## Approaches considered
| Approach | Trade-off | Decision |
|---|---|---|
| A. Full node-by-node workflows as in docs/13 §13.1/13.2 | More nodes to build, but native KNIME nodes for everything except the FFT; matches the team plan and CLAUDE.md | **Chosen** (required by CLAUDE.md and the team plan) |
| B. Short version: one Python Script node doing all windowing and features | Faster to build, but hides the engine's work in Python; already reverted in git history | Rejected |
| C. Reuse `sensor_project 1` (KNIME "Fast Fourier" component + chunk loop) | Existing work, but different outputs and columns than Python expects, and hard to explain | Rejected |

## Design

### 1. FFT tests (`tests/test_fft_features.py`)
Import the module from `knime/scripts/fft_features.py` by file path (it is a KNIME script, not a package;
outside KNIME `knio` is `None`, so only the functions load). Tests, using fs = 4096 Hz and n = 8192:
- **Known sine amplitudes:** a sine of amplitude A at an exact bin frequency (e.g. 25 Hz, A = 2.0)
  gives `amplitude_at(..., 25)` ≈ A; two sines (25 Hz A=2, 50 Hz A=0.5) are both recovered.
- **0 Hz offset removal:** adding a constant (e.g. +10) leaves the spectrum unchanged and `amps[0]` ≈ 0.
- **Frequency resolution:** `freqs[1] - freqs[0]` = 0.5 Hz, `len(freqs)` = 4097, last bin = 2048 Hz.
- **amplitude_at:** returns 0.0 when no bin lies in the band; picks the tallest peak within ±1 Hz.
- **Periodicity:** a pure tone at f_rot gives ≈ 1.0; white noise gives a small value; all-zero signal gives 0.0.
Run `python -m pytest`; the existing code is expected to pass (TDD order is still followed: each test
is run and seen to behave as expected; if one fails, systematic-debugging is used before changing code).

### 2. Workflow `01_feature_engine` (built by Divisha in the KNIME window)
Exactly §13.1: CSV Reader → component "Window Features" (Column Filter, Row Filter row number > 40960,
Math Formula `floor($$ROWINDEX$$ / 8192)` → `window_id`, GroupBy mean/std/count, Column Renamer,
Row Filter `n_samples` = 8192, Python Script with `fft_features.py`, Joiner on `window_id`, Column Filter
dropping `n_samples`) → CSV Writer; the component copied for the baseline. Built and checked directly
on the **real** files (Divisha's decision: there are no sample files on this PC): `knime_io/current_input.csv`
= 3E and `knime_io/current_baseline.csv` = 0E, already in place.
Every node labelled.

### 3. Workflow `03_model_training` (built by Divisha in the KNIME window)
Exactly §13.2: 5 CSV Readers → 5 Constant Value Column (`level` String 0..4) → Concatenate →
Math Formula block → Row Splitter (block = 2 is test) → Random Forest Learner (100 trees, static seed,
the 10 listed features) / Predictor → Scorer → 2 CSV Writers; Model Writer → `severity_rf_model.zip`.
Its inputs are produced on the real files with `python main.py train-model --knime-mode manual`
(01 executed in the window for each of 0E..4E), building 03 before the last Enter.

### 4. Batch-mode check and sharing
Close the workflows in the KNIME window (they hold `.knimeLock`), then `python main.py train-model`
(batch mode, `data/raw`), which runs 01 five times then 03, one KNIME process at a time. Record the
accuracy. `python main.py share`, commit `shared/`, push.

### 5. Local settings (`.env`, not committed)
Copied from `.env.example` with:
`KNIME_EXECUTABLE=D:\knime_5.12.0\knime.exe` and `KNIME_WORKFLOWS_DIR=D:\knime_workspace\shaft_unbalance_agentic`.
Checked with `python main.py check`.

### 6. Process
Superpowers skills throughout; commit after each step with a clear message; push to
`divisha-features-model` only; `docs/divisha/PROGRESS.md` ticked as phases finish; code review saved in
`docs/superpowers/reviews/` at the end.

## Calls made by Claude (please check)
- New workflows go in `shaft_unbalance_agentic`; `sensor_project 1` is ignored.
- Project-specific `knime_io` path used in all nodes instead of the docs' example path.
- Workflow 01 uses the script's default 4096 Hz / 8192 samples (it does not read `control.csv`).
- The FFT test file loads the script by path rather than turning `knime/scripts` into a package.
- Test signals use frequencies that sit exactly on a 0.5 Hz bin, so the expected amplitudes are exact
  (within 1%) and easy to explain.

## Left to the builder
Exact node positions and labels in KNIME; tolerance values in the tests (about 1%).
