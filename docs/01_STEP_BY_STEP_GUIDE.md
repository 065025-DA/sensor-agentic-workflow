# 01. Step-by-step guide (start here)

Written for someone who has never run a project like this. Follow the phases in order. Each phase ends with a **check** so you know it worked before moving on.

Commands are shown for **Windows (PowerShell)**; Mac differences are noted.

**Who does what:** `docs/12_TEAM_PLAN.md`. Divisha (college computer) processes the raw data and shares the small results in `shared/`; Archit and Sana (8 GB laptops) run everything with `--reuse-features` and never need the raw CSVs.

---

## Phase 0. Install the tools (once per laptop, about 45 minutes)

| Tool | Why | Get it |
|---|---|---|
| Python 3.11 | runs the agents | https://www.python.org/downloads/ (Windows: tick **"Add Python to PATH"**) |
| KNIME Analytics Platform 5.x | the data-processing and modelling engine | https://www.knime.com/downloads |
| Git | download and upload the repo | https://git-scm.com/downloads |
| Ollama (0.35 or newer) | runs the AI models free on your laptop | https://ollama.com/download |
| Node.js (LTS) | runs n8n | https://nodejs.org |

In KNIME: **Menu (☰) → Install extensions → "KNIME Python Integration"** → install → restart KNIME.

**Check** in a new terminal:

```bash
python --version      # 3.11.x   (Mac: python3 --version)
git --version
ollama --version      # 0.35 or higher
node --version
```

---

## Phase 1. Get the project (5 minutes)

Clone into `C:\` so the KNIME file paths stay short and identical on every laptop:

```bash
cd C:\
git clone https://github.com/065025-DA/sensor-agentic-workflow.git
cd sensor-agentic-workflow
python -m venv .venv
.venv\Scripts\activate            # Mac: source .venv/bin/activate
pip install -r requirements.txt
```

Activate the environment (`.venv\Scripts\activate`) every time you open a new terminal for the project.

**Check:** `python -c "import crewai, pandas; print('ok')"` prints `ok`.

---

## Phase 2. Get the data (10 minutes)

1. https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft → sign in → **Download** → unzip.
2. Copy **only** `0E.csv, 1E.csv, 2E.csv, 3E.csv, 4E.csv` into `data/raw/`.

**Check:** `python main.py check` lists the five CSV files.

---

## Phase 3. Get the AI models (15 minutes, mostly downloading)

```bash
ollama pull llama3.2      # text model: the crewAI agents write explanations with it
ollama pull nimble        # Jev-style decision model (about 8 GB RAM)
```

Weak laptop? `ollama pull tev1:0.8b` and put `JEV_MODEL=tev1:0.8b` in `.env`.

**Check:** `python main.py check` shows `ready` for the crewAI LLM and the Jev model. (If not, the project still runs: decisions use the documented rules and each log says so.)

---

## Phase 4. Build the three KNIME workflows (about 1.5 hours, together)

Follow **`docs/13_KNIME_BUILD_GUIDE.md`** exactly. Build on the small synthetic files first (`python main.py make-sample`) so every test run takes seconds. Order:

1. `01_feature_engine`
2. `03_model_training`
3. `02_analysis_engine`

Then export each one (`knime/workflows/*.knwf`) and push to GitHub so the other two members can import them instead of building again.

**Check:** each workflow executes with every node green and writes its output files into `knime_io/`.

---

## Phase 5. Connect Python to KNIME (10 minutes)

Copy `.env.example` to `.env` and set:

```
KNIME_EXECUTABLE=C:\Program Files\KNIME\knime.exe
KNIME_WORKFLOWS_DIR=C:\Users\<your name>\knime-workspace\sensor_project
```

**Check:** `python main.py check` shows **found** for the KNIME program and all three workflows.

Quick end-to-end test on sample data:

```bash
python main.py train-model --folder data/sample
python main.py run --input data/sample/3E.csv --offline
```

If batch mode misbehaves, add `--knime-mode manual`: Python tells you which workflow to execute in the KNIME window and continues by itself when KNIME's output files appear.

---

## Phase 6. Look at the real data before trusting results (1 hour, together)

The professor's rule is to analyse first, then build. Run the feature engine on the real files:

```bash
python main.py train-model        # runs 01 on 0E..4E, then 03 (Random Forest)
```

In KNIME, open `01_feature_engine`, look at the Line Plot of `Vibration_1_amp_1x` and `rpm_mean`, and open `knime_io/features_level_0.csv` and `features_level_4.csv`. Note for the report:
- the RPM range and how speed changes over time,
- whether the 1x amplitude is visibly higher in 4E than in 0E at similar speeds,
- the Random Forest accuracy and confusion matrix (`knime_io/severity_model_report.md` and the Scorer view).

---

## Phase 7. Full agentic runs (30 minutes)

```bash
python main.py run --input data/raw/3E.csv        # one file, agents + KNIME + Jev
python main.py batch                              # 0E..4E + runs/batch_results.md
```

**Check:**
- each run folder in `runs/` has `00_run_summary.md` and the five agent files `01` to `05`;
- `runs/batch_results.md` shows the true level next to the system's decision;
- `runs/actions_log.csv` lists every action.

**Good results:** 0E gives NORMAL, while 3E and 4E give WATCH or CRITICAL. If 0E is not NORMAL, read `docs/05_ZSCORE_AND_STATES_EXPLAINED.md` section "Tuning", change one setting, re-run, and note the change for the report.

---

## Phase 8. Automate with n8n (30 minutes)

Terminal 1: `python api.py`. Terminal 2: `npx n8n`. Open http://localhost:5678 and build the workflow from `docs/07_N8N_SETUP.md` section 7.3. Execute it once with `0E.csv` and once with `4E.csv`, and take screenshots.

---

## Phase 9. Save results, report, viva

```bash
mkdir results
# copy: runs/batch_results.md, one run folder per action level, knime_io/severity_model_report.md
git add results knime/workflows
git commit -m "Add KNIME workflows and results on real data"
git push
```

Then:
1. write the report from `docs/11_REPORT_TEMPLATE.md` (impersonal past tense);
2. tick every line in `docs/09_REQUIREMENTS_CHECKLIST.md`;
3. practise `docs/10_VIVA_PREP.md`. Everyone must be able to explain the FFT script and the KNIME nodes.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` not found (Windows) | reinstall Python with "Add to PATH", or use `py` |
| Python Script node error "no module knime" / environment | KNIME preferences → Python → select **Bundled** environment |
| Joiner finds no matches | `window_id` must be an integer on both sides (Math Formula "Convert to Int" ticked) |
| Rule Engine does not see `method_1` | connect the red variable port from Table Row to Variable |
| Model Reader fails in 02 | run `03_model_training` first (`python main.py train-model`) |
| Batch run: "did not produce fresh ... files" | open `knime_io/<workflow>_batch.log`; check `KNIME_WORKFLOWS_DIR`; or use `--knime-mode manual` |
| KNIME slow / out of memory on real files | in the KNIME install folder, edit `knime.ini` and raise `-Xmx` (e.g. `-Xmx8g`), then restart KNIME |
| `NOT reachable` for the LLM or Jev | start the Ollama app; `ollama list` |
| n8n cannot reach the API | n8n in Docker must use `http://host.docker.internal:5000/run` |
