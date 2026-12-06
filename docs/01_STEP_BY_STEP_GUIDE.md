# 01. Step-by-step guide (start here)

Written for someone who has never run a project like this. Follow the phases in order. Each phase ends with a **check** so you know it worked before moving on.

Commands are given for **Windows (PowerShell)** and **Mac/Linux**. Where only one command is shown, it is the same on both.

---

## Phase 0. Install the tools (once per laptop, about 45 minutes)

| Tool | Why | Get it |
|---|---|---|
| Python 3.11 | runs all the code | https://www.python.org/downloads/ (Windows: tick **"Add Python to PATH"** during install) |
| Git | downloads and uploads the repo | https://git-scm.com/downloads |
| VS Code | edit and read code | https://code.visualstudio.com |
| Ollama (version 0.35 or newer) | runs the AI models free on your laptop | https://ollama.com/download |
| Node.js (LTS) | needed to run n8n | https://nodejs.org |

**Check:** open a new terminal and run

```bash
python --version      # Python 3.11.x   (Mac: python3 --version)
git --version
ollama --version      # must be 0.35 or higher
node --version
```

---

## Phase 1. Get the project (5 minutes)

```bash
git clone https://github.com/065008gif/sensor-agentic-workflow.git
cd sensor-agentic-workflow
```

Create a private Python environment so the project's libraries don't clash with others:

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Mac/Linux
python3 -m venv .venv
source .venv/bin/activate
```

Your prompt now starts with `(.venv)`. Do this `activate` step every time you open a new terminal for the project.

```bash
pip install -r requirements.txt
```

**Check:** `python -c "import crewai, scipy, sklearn; print('ok')"` prints `ok`.

---

## Phase 2. Get the data (10 minutes)

1. Open https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft and sign in (free account).
2. Click **Download**. Unzip.
3. Copy **only** `0E.csv, 1E.csv, 2E.csv, 3E.csv, 4E.csv` into `data/raw/`.

Skip the `D` files: they are about 107 minutes each and not needed.

**Check:** `python main.py check` lists the five CSV files.

> Laptop has only 8 GB RAM? Add `--max-seconds 600` to the commands below to use the first 10 minutes of each file.

---

## Phase 3. Get the AI models (15 minutes, mostly download time)

```bash
ollama pull llama3.2      # text model: the crewAI agents use it to write explanations
ollama pull nimble        # Jev-style decision model (about 8 GB RAM needed)
```

Weak laptop? Use the small decision model instead:

```bash
ollama pull tev1:0.8b
```

and create a file called `.env` in the project folder containing the line `JEV_MODEL=tev1:0.8b`.

**Check:** `python main.py check` shows `ready` for both the crewAI LLM and the Jev model.

> If either shows `NOT reachable`, the project still runs: agents use templates and decisions use the documented rules. Each .md file says which was used. For the final submission, try to have both `ready`.

---

## Phase 4. Understand the data before modelling (1 to 2 hours, do this as a team)

The professor's core rule is to analyse first, then build. Open the files and look:

1. Open `examples/sample_run_3E/00_run_summary.md` to see what the finished system produces.
2. Read `docs/03_DATASET.md` and `docs/05_ZSCORE_AND_STATES_EXPLAINED.md`.
3. Run one file quickly on 5 minutes of data:

```bash
python main.py run --input data/raw/0E.csv --max-seconds 300
```

4. Open the new folder in `runs/` and look at `states.png` (speed changes over time) and `spectrum_comparison.png` (the 1x peak).

Note in your group's notes: the RPM range, how speed changes over time, and whether the 1x peak is visible. These observations go into the report's "Data understanding" section.

---

## Phase 5. Build the model (10 minutes)

```bash
python main.py train-model
```

This trains the Random Forest that predicts unbalance level 0 to 4 and writes `models/severity_model_report.md` (accuracy, confusion matrix, most important features). Copy those numbers into the report.

---

## Phase 6. Run the full agentic workflow (20 minutes)

One file:

```bash
python main.py run --input data/raw/3E.csv
```

All five files with a comparison against the truth:

```bash
python main.py batch
```

**Check:**
- `runs/` holds one time-stamped folder per run, each with `00_run_summary.md` and the five agent files `01` to `05`.
- `runs/batch_results.md` shows, for each file, the true level next to the system's decision.
- `runs/actions_log.csv` lists every action.

**What good results look like:** `0E` gives NORMAL, while `3E` and `4E` give WATCH or CRITICAL. If `0E` is not NORMAL or the levels are mixed up, read `docs/05_ZSCORE_AND_STATES_EXPLAINED.md` section "Tuning" before changing anything, and write down what you changed and why.

---

## Phase 7. Automate with n8n (30 minutes)

Terminal 1, start the Python API:

```bash
python api.py
```

Terminal 2, start n8n:

```bash
npx n8n
```

Open http://localhost:5678, then import `n8n/sensor_workflow.json`. Full instructions, including Docker, are in `docs/07_N8N_SETUP.md`.

**Check:** clicking **Execute workflow** creates a new `runs/` folder and the IF branch matches the action level.

Take screenshots of the n8n canvas and of an execution for the report.

---

## Phase 8. Push your results to GitHub

`runs/` and `models/` are ignored by git because they change every run. Copy the final evidence into the tracked `results/` folder:

```bash
mkdir results
# copy the best run folders, runs/batch_results.md and models/severity_model_report.md into results/
git add .
git commit -m "Add results from real dataset"
git push
```

---

## Phase 9. Report and viva

1. Fill in `docs/11_REPORT_TEMPLATE.md` using your results. It is written in impersonal past tense, as required.
2. Tick every line of `docs/09_REQUIREMENTS_CHECKLIST.md`.
3. Each member practises `docs/10_VIVA_PREP.md`. Everyone must be able to explain `src/fft_analysis.py` line by line (`docs/04_FFT_EXPLAINED.md`).

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` not found (Windows) | reinstall Python with "Add to PATH" ticked, or use `py` instead of `python` |
| `MemoryError` / laptop freezes | add `--max-seconds 600` |
| `NOT reachable` for the LLM or Jev | start the Ollama app; run `ollama list` to confirm the models are pulled |
| crewAI step is very slow | normal on CPU (about 1 to 2 min per agent). Use `--offline` for quick tests |
| n8n cannot reach the API | n8n in Docker must use `http://host.docker.internal:5000/run` |
| `ModuleNotFoundError` | the virtual environment is not active: run the `activate` command again |
