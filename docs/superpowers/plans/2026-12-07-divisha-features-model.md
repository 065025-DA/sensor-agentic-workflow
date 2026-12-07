# Divisha's part (FFT tests, KNIME 01 and 03, real-data runs) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Test the FFT functions, point Python at KNIME, build workflows 01 and 03 as in docs/13, run them on the five real files and share the results.

**Architecture:** KNIME does the data processing and modelling (native nodes, plus one Python Script node running `knime/scripts/fft_features.py`). Python (`main.py`, `src/knime_runner.py`) copies files into `knime_io/` and starts KNIME in batch mode. pytest checks the FFT functions outside KNIME.

**Tech Stack:** Python 3.11 (venv), NumPy, pandas, pytest; KNIME 5.12 portable with the Python Integration (bundled environment).

**Spec:** `docs/superpowers/specs/2026-12-07-divisha-features-model-design.md`

## Global Constraints
- Branch `divisha-features-model` only; never push to `main`.
- Install nothing; KNIME memory stays at `-Xmx8092m`; one KNIME run at a time.
- `KNIME_EXECUTABLE=D:\knime_5.12.0\knime.exe`
- `KNIME_WORKFLOWS_DIR=D:\knime_workspace\shaft_unbalance_agentic`
- KNIME file paths: `C:\Users\ubuntu\Documents\sensor-agentic-workflow\knime_io\<file>`
- Sampling rate 4096 Hz, window 8192 samples, start-up skip 40960 rows.
- Raw data, `.env` and `knime_io/` are never committed (git-ignored).
- Simple, commented code that Divisha can explain line by line.

## Review Focus
1. Sine whose frequency is not exactly on a 0.5 Hz bin (real speeds vary): `amplitude_at` should still find the peak within ±1 Hz, with an amplitude a little below A because the Hann window spreads it. Test `test_off_bin_sine_amplitude_close` in Task 1.
2. Large DC offset combined with a sine (sensor bias): the sine's amplitude must not change. Test `test_offset_does_not_change_sine_amplitude` in Task 1.
3. Target frequency outside the spectrum (e.g. 3000 Hz > 2048 Hz Nyquist): `amplitude_at` returns 0.0, not an error. Test `test_amplitude_at_outside_range_is_zero` in Task 1.
4. A flat signal (sensor reading constant, e.g. disconnected): periodicity 0.0, no division by zero. Test `test_periodicity_of_constant_signal_is_zero` in Task 1.
5. Workflow open in the KNIME window while batch mode runs (`.knimeLock`): close the workflows before `train-model` (Task 5 step 1).

---

### Task 1: FFT tests (`tests/test_fft_features.py`)

**Files:**
- Create: `tests/test_fft_features.py`
- Test target (exists, change only if a test exposes a bug): `knime/scripts/fft_features.py`

**Interfaces:**
- Consumes: `amplitude_spectrum(signal, fs) -> (freqs, amps)`, `amplitude_at(freqs, amps, target_hz, tolerance_hz=1.0) -> float`, `periodicity(freqs, amps, f_rot, tolerance_hz=1.0) -> float`
- Produces: nothing used by other tasks.

Load the script by path with `importlib.util.spec_from_file_location("fft_features", <repo>/knime/scripts/fft_features.py)` (outside KNIME `knio` is `None`, so only the functions load). Constants `FS = 4096`, `N = 8192`, `t = np.arange(N) / FS`. Tolerance `rel=0.01` unless stated.

- [ ] **Step 1: Write the tests, one at a time (red → green each)**
  - `test_frequency_resolution_is_half_hz`: `freqs[1]-freqs[0] == 0.5`, `len(freqs) == 4097`, `freqs[-1] == 2048`.
  - `test_known_sine_amplitude`: 2.0·sin(2π·25t) → `amplitude_at(freqs, amps, 25) ≈ 2.0`.
  - `test_two_sines_both_recovered`: 2.0 at 25 Hz + 0.5 at 50 Hz → ≈ 2.0 and ≈ 0.5.
  - `test_offset_removed_at_zero_hz`: constant 10 + sine → `amps[0] < 1e-6` (offset is gone, only tiny leakage).
  - `test_offset_does_not_change_sine_amplitude`: sine with and without +10 → same amplitude at 25 Hz.
  - `test_off_bin_sine_amplitude_close`: A = 1.0 at 25.25 Hz → `amplitude_at(…, 25.25)` between 0.8 and 1.0.
  - `test_amplitude_at_outside_range_is_zero`: target 3000 Hz → `0.0`.
  - `test_amplitude_at_picks_tallest_peak_in_band`: 1.0 at 25 Hz + 0.3 at 26 Hz (both inside the ±1 Hz band) → ≈ 1.0 at target 25.
  - `test_periodicity_of_pure_tone_is_one`: sine at f_rot = 25 Hz → `periodicity ≈ 1.0` (abs 0.01).
  - `test_periodicity_of_noise_is_small`: seeded normal noise (`np.random.default_rng(0)`) → `< 0.05`.
  - `test_periodicity_of_constant_signal_is_zero`: all 5.0 → `0.0`.

- [ ] **Step 2: Run** `python -m pytest tests/test_fft_features.py -v`. Since the functions exist, a test that passes at once is checked by briefly breaking the expected value (e.g. 2.0 → 3.0), seeing it fail, then restoring. A real failure → superpowers:systematic-debugging before touching `fft_features.py`.

- [ ] **Step 3: Run the whole suite** `python -m pytest` → all pass.

- [ ] **Step 4: Commit and push** — `git add tests/test_fft_features.py` → "Add test-first FFT tests for amplitude_spectrum, amplitude_at and periodicity"; tick phase 2 in `docs/divisha/PROGRESS.md` in the same commit.

### Task 2: Local KNIME settings (`.env`, not committed)

**Files:** Create `.env` (copy of `.env.example`), git-ignored.

- [ ] **Step 1:** Copy `.env.example` to `.env`; set `KNIME_EXECUTABLE=D:\knime_5.12.0\knime.exe` and `KNIME_WORKFLOWS_DIR=D:\knime_workspace\shaft_unbalance_agentic`.
- [ ] **Step 2: Verify** `python main.py check` → KNIME program **found**; `01_feature_engine` **found** (02 and 03 show missing until built). `git status` does not list `.env`.
- [ ] **Step 3:** Nothing to commit for `.env`. Push the branch so it is up to date.

### Task 3: Workflow `01_feature_engine` (Divisha, KNIME window)
- [ ] Inputs are the **real** files, already in place (no sample files on this PC): `knime_io/current_input.csv` = `data/raw/3E.csv`, `knime_io/current_baseline.csv` = `data/raw/0E.csv`. Each is about 7 million rows, so each execution takes minutes; build node by node, executing only up to the node being checked.
- [ ] Build in `D:\knime_workspace\shaft_unbalance_agentic\01_feature_engine` exactly as docs/13 §13.1, project `knime_io` paths, every node labelled.
- [ ] Verify: Execute all, all nodes green; `features_input.csv` / `features_baseline.csv` have columns `window_id, rpm_mean, rpm_std, Vibration_k_rms, Vibration_k_amp_1x, Vibration_k_amp_2x, Vibration_k_periodicity`. Save, screenshot to `docs/superpowers/screenshots/`.
- [ ] Commit (screenshot + PROGRESS phase 3) and push.

### Task 4: Workflow `03_model_training` (Divisha, KNIME window)
- [ ] `python main.py train-model --knime-mode manual` (real files in `data/raw`); execute 01 in the KNIME window each time it asks (five times), pressing Enter after each.
- [ ] Before the last Enter, build `03_model_training` in the same group exactly as §13.2.
- [ ] Verify: Execute all green; `model_accuracy.csv`, `confusion_matrix.csv`, `severity_rf_model.zip` in `knime_io`; press Enter → `severity_model_report.md` written.
- [ ] Commit (screenshot + PROGRESS phases 5 and 6, accuracy noted) and push.

### Task 5: Real-data run and sharing
- [ ] Close 01 and 03 in the KNIME window (removes `.knimeLock`).
- [ ] Automation check: `python main.py train-model` (batch, `data/raw`) reruns 01 x5 and 03 with no window; one KNIME process at a time. The accuracy must equal Task 4's (static seed). Expected: "Test accuracy: …", five `features_level_k.csv`.
- [ ] `python main.py share`; check `shared/` has the 5 feature files, model zip, accuracy, confusion matrix, report.
- [ ] Commit `shared/` ("Add real features and severity model from 0E-4E") + PROGRESS phase 7, push, tell the team.

### Task 6: Wrap-up
- [ ] Export `.knwf` files to `knime/workflows/` (§13.5), commit.
- [ ] superpowers:verification-before-completion, then superpowers:requesting-code-review → `docs/superpowers/reviews/`.
