# 08. Module guide: every Python module described

The brief: *"your code must be explainable, simple, modular and well-commented. Each python-module must be properly described."*

Each module also starts with a docstring stating its purpose, inputs and outputs.

## Entry points

### `main.py`
Command-line entry. Subcommands: `check` (are data and models ready), `run` (one full agentic run), `batch` (all five files plus a truth comparison table in `runs/batch_results.md`), `train-model` (Random Forest), `make-sample` (synthetic test files). Each subcommand is one small function `cmd_*`.

### `api.py`
Flask web server for n8n. `GET /health` returns OK; `POST /run` runs `pipeline.run()` and returns the decision JSON. Exists because n8n talks to programs through web requests.

### `config.py`
All settings: folders, dataset facts (4096 Hz, column names), window length, thresholds, model names. Reads an optional `.env` file. Change behaviour here, never inside the modules.

## Analysis modules (`src/`) — Python computes

### `data_loader.py`
- `load_sensor_file(path)`: reads the needed columns, skips the first 10 s (motor start-up), drops missing rows, stores the file name and true level (from the name, for evaluation only).
- `profile(df)`: row count, duration, RPM range, mean/std/min/max per thread. Feeds the Data Inspector.

### `windowing.py`
- `rms(x)`: overall vibration level.
- `build_window_table(df)`: cuts the signal into 2-second windows; per window the mean RPM, and per thread RMS, 1x amplitude, 2x amplitude, periodicity. Flags windows where speed changes more than 2%.

### `fft_analysis.py`
The FFT, explained line by line in `docs/04_FFT_EXPLAINED.md`.
- `amplitude_spectrum`: Hann-windowed FFT, scaled so a sine of amplitude A shows as A.
- `amplitude_at`: largest amplitude within +/- 1 Hz of a target frequency.
- `periodicity`: share of energy at 1x, 2x, 3x the rotation frequency.
- `window_fft_features`: all FFT numbers for one window.

### `states.py`
`SpeedStateModel`: KMeans on baseline RPM finds low / medium / high speed states (sorted by centre); `label()` adds a `state` column to any window table.

### `zscore_analysis.py`
- `fit_baseline_stats`: mean and std of a feature per state, and globally.
- `zscores`: z of every window against its own state (or globally).
- `flag_anomalies`: z > 3.

### `strategy.py`
- `thread_evidence`: periodicity and speed dependence per thread.
- `rule_recommendation`: the documented fallback rule.
- `evidence_as_text`: the plain-English state sent to the Jev model.

### `severity_model.py`
Random Forest (scikit-learn) predicting unbalance level 0 to 4 from speed, RMS and FFT features. Block-wise train/test split. Saves the model and a Markdown report with accuracy, confusion matrix and feature importances.

## Decision and agent modules

### `jev_client.py`
- `ask(state, questions)`: POST to `/v1/systemone`; returns the answers, or `None` if unreachable.
- `read_choice`, `read_noul`, `read_score`: read each answer type safely.
- `strategy_question()`, `health_questions()`: the questions this project asks.

### `agents.py`
The five crewAI agents (role, goal, backstory). `explain()` runs one agent on the facts and decision with the local LLM, or fills an offline template. Agents never compute numbers; they are told to use only the facts given.

### `actions.py`
- `choose_action`: NORMAL / WATCH / CRITICAL from P(unbalanced) and severity.
- `execute`: writes the maintenance ticket, appends to `runs/actions_log.csv`, returns the action for n8n.

### `report_writer.py`
Creates `runs/YYYY-MM-DD_HH-MM-SS/` and writes each agent's .md file in a fixed three-part layout (facts, decision, explanation), plus the run summary.

### `plots.py`
Saves `spectrum_comparison.png`, `zscore_timeline.png` and `states.png` into the run folder.

### `pipeline.py`
The conductor: `run()` executes the five agent steps in order. The helpers `_choose_method`, `_analyse`, `_decide` and `_summary` each do one step.

## Tools

### `tools/make_sample_data.py`
Builds small synthetic CSVs with the real column names from a simple physical model (1x force grows with unbalance x speed squared, plus noise). For testing code only; never for reported results.

### `n8n/sensor_workflow.json`
The n8n workflow to import (see `docs/07_N8N_SETUP.md`).
