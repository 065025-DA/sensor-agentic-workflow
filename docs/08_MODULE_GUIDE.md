# 08. Module guide: every workflow and Python module described

The brief: *"your code must be explainable, simple, modular and well-commented. Each python-module must be properly described."*

## A. KNIME workflows (the engine)

Node-by-node build instructions: `docs/13_KNIME_BUILD_GUIDE.md`. Exported files: `knime/workflows/`.

### `01_feature_engine`
Turns raw readings into one row per 2-second window. Component **Window Features** (used for both input and baseline): Column Filter → Row Filter (drop 10 s start-up) → Math Formula (`window_id`) → GroupBy (mean/std RPM, std per thread = RMS) → Column Renamer → Row Filter (complete windows) ∥ Python Script (FFT) → Joiner → Column Filter. Writes `features_input.csv`, `features_baseline.csv`.

### `02_analysis_engine`
Reads `control.csv` (agent decisions) as flow variables. k-Means finds speed states on the healthy baseline; GroupBy gives healthy mean/std per state; Cluster Assigner labels input windows; Joiner attaches the right statistics; six Math Formula nodes compute `z_rms_k` and `z_fft_k`; three Rule Engine nodes set `flag_k` using the method the agent chose; Model Reader + Random Forest Predictor add `Prediction (level)`. Writes `window_results.csv`, `states.csv`.

### `03_model_training`
Concatenates the features of 0E to 4E with a `level` label, splits by 30-second blocks (every third block = test), trains a Random Forest Learner, scores it (Scorer), writes the model (Model Writer) and the accuracy and confusion matrix.

### `knime/scripts/window_features.py`
The code inside workflow 01's Python Script node: Hann-windowed NumPy FFT per window and per thread, returning the 1x and 2x amplitudes and periodicity. Explained line by line in `docs/04_FFT_EXPLAINED.md`.

## B. Python: entry points

### `main.py`
Command line. `check` (data, KNIME, models ready?), `train-model` (KNIME 01 on each file, then KNIME 03), `run` (one full agentic run), `batch` (all five files plus a truth table in `runs/batch_results.md`), `make-sample` (synthetic test files). Option `--knime-mode batch|manual|simulate`.

### `api.py`
Flask web server for n8n: `GET /health`, `POST /run` (runs the pipeline, which runs KNIME, and returns the decision JSON).

### `config.py`
All settings: folders, dataset facts, window length, thresholds, KNIME program and workflow paths, model names. Reads an optional `.env` file.

## C. Python: the agent side (`src/`)

### `knime_runner.py`
The bridge to KNIME. `prepare_inputs` copies the chosen files into `knime_io/`; `write_control` writes the agent's decisions to `control.csv`; `run_workflow` starts KNIME in batch mode (or asks you to run it manually) and waits for fresh output files; `read_output` loads KNIME's CSVs.

### `strategy.py`
From KNIME's baseline features, measures per thread the **periodicity** and the **speed dependence** (correlation of RMS with RPM); `rule_recommendation` is the documented fallback; `evidence_as_text` is the state sent to the Jev model.

### `jev_client.py`
Sends a state and typed questions to the Jev decision model (`POST /v1/systemone`) and reads choice / yes-no / score answers. Holds the project's questions.

### `agents.py`
The five crewAI agents (role, goal, backstory). `explain()` runs an agent on facts and a decision using the local LLM, or fills an offline template.

### `actions.py`
`choose_action` (NORMAL / WATCH / CRITICAL) and `execute` (ticket, `actions_log.csv`, JSON for n8n).

### `report_writer.py`
Creates `runs/YYYY-MM-DD_HH-MM-SS/` and writes each agent's .md file (facts, decision, explanation) plus the summary.

### `plots.py`
`zscore_timeline.png` and `states.png` from KNIME's `window_results.csv`.

### `pipeline.py`
Runs the five agent steps in order, calling KNIME at steps 1 and 3. Helpers: `_profile`, `_choose_method`, `_name_states` (orders KNIME's clusters by RPM into low / medium / high), `_summarise_results`, `_decide`, `_summary`.

## D. Testing only (not part of the submitted engine)

### `reference_python/`
A Python copy of the KNIME logic (loader, windowing, FFT, k-Means states, z-scores). Used only to check KNIME's numbers and by the simulator.

### `tests/simulate_knime.py`
Writes files with the same columns as the three KNIME workflows, so the agent side can be tested on a computer without KNIME (`--knime-mode simulate`). Runs made this way are labelled **SIMULATED** in every log and are never used as results.

### `tools/make_sample_data.py`
Small synthetic CSVs with the real column names, for building and testing the KNIME workflows quickly.

### `n8n/sensor_workflow.json`
The n8n workflow to import (`docs/07_N8N_SETUP.md`).
