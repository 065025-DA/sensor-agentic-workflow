# 12. Team plan (submission 8 December)

**Principle:** the college computer does all the heavy computing (raw data, big AI models, final runs). The two laptops only build and test with small files and small models. Everyone owns core work.

Order: **Divisha → Archit → Sana**. Everyone starts in the morning on the sample data; only the real-data steps wait on each other.

## Divisha (college computer): data, FFT, model and all heavy runs
**Branch:** `divisha-features-model`

| Task | Importance | Time |
|---|---|---|
| Setup on the college PC: Python, KNIME + Python extension, Ollama (portable KNIME ZIP if installing is blocked), clone, Kaggle data | supporting | 1 h |
| **KNIME `01_feature_engine`** with the **FFT** (`docs/13` §13.1) | **core** | 2 h |
| **KNIME `03_model_training`** (§13.2) and `python main.py train-model` on the five real files; `python main.py share`; push `shared/` | **core**: everyone depends on it | 1.5 h |
| **Final full runs** (heavy): pull Archit's workflow 02 and settings, `ollama pull nimble` + `llama3.2`, then `python main.py batch` and one run per file with LLM + Jev ON; push the run folders | **core**: produces the evidence | 1 h |
| Label nodes, export `.knwf`, report: Dataset, FFT method, Severity model | supporting | 1 h |

**Viva:** dataset, FFT line by line (`docs/04`), Random Forest, how the final runs were produced.
**Push before leaving the college PC, every time.**

## Archit (8 GB laptop): analysis engine and agents
**Branch:** `archit-analysis-agents`

| Task | Importance | Time |
|---|---|---|
| **KNIME `02_analysis_engine`** (§13.3): speed states, z-scores, Rule Engine applying the agent's decision. Export `.knwf` and push | **core** | 2.5 h |
| **Agents 1-4 + Jev integration**: configure and test the agent pipeline on his laptop with small models (`llama3.2:1b`, `tev1:0.8b`) and `--reuse-features`; tune the Jev questions and the strategy rule; write the final `.env` used on the college PC | **core** | 2 h |
| Hand-over to Divisha for the final runs: workflow 02 + `.env` pushed, short "how to run" note | **core** | 0.5 h |
| Architecture diagram (draw.io); report: Architecture, Speed states and z-scores, Agents and Jev | supporting | 1.5 h |

**8 GB settings:** `-Xmx3g` in `knime.ini`, `CREW_LLM_MODEL=ollama/llama3.2:1b`, `JEV_MODEL=tev1:0.8b`, close Chrome; always `--reuse-features` (never touches the raw data). The big models (`nimble`) run only on the college PC.

**Viva:** architecture, how the agents steer KNIME via `control.csv`, Jev questions and probabilities, states vs anomalies.

## Sana (laptop): actions and automation
**Branch:** `sana-actions-automation`

| Task | Importance | Time |
|---|---|---|
| **Action Officer (agent 5)**: `src/actions.py` NORMAL / WATCH / CRITICAL thresholds, ticket, action log; justify the thresholds | **core** | 1 h |
| **Build the n8n workflow from scratch** + Gmail alert (`docs/07` §7.3), tested on her laptop with `"reuse_features": true` and `"offline": true` (light, no big models) | **core** (required tool) | 2 h |
| Final n8n demo on the college PC with the full models: one 0E run (NORMAL), one 4E run (CRITICAL), screenshots + the alert email; export `n8n/sensor_workflow.json` | **core** | 0.5 h |
| Results analysis: z-score vs FFT table, 2 charts, Results and Discussion | supporting | 1.5 h |
| Cross-check of KNIME's FFT numbers vs `reference_python/`; compile report, references, viva sheet | supporting | 1 h |

**Viva:** how a probability becomes an action, the 0.30 / 0.70 thresholds, n8n end to end.

## Where each thing runs

| Work | Machine | Why |
|---|---|---|
| KNIME 01 on raw 28-minute files, model training | college PC | 7 million rows per file |
| Big models (`nimble` 9B, `llama3.2` 3B) and final runs | college PC | about 10 GB of memory together |
| Building and testing workflow 02 and the agents | Archit's laptop | small feature files, small models |
| Building and testing n8n and the actions | Sana's laptop | offline / small files |
| Final n8n demo | college PC | needs the full stack |

## Dependencies

```
Divisha: real features + model in shared/ (by ~1 pm)
   -> Archit: tests workflow 02 + agents on real features, pushes workflow 02 + .env (by ~3 pm)
      -> Divisha: final full runs on the college PC (~3-4 pm)
         -> Sana: n8n demo on the college PC, results analysis, report
```

## Timeline

| When | Divisha (college PC) | Archit | Sana |
|---|---|---|---|
| Morning | setup, workflow 01 | install, workflow 02 on sample data | Action Officer, n8n on sample data |
| **~1 pm** | **push real features + model** | | |
| Afternoon | workflow 03 report notes | test on real features, **push workflow 02 + .env by ~3 pm** | n8n with Gmail, tested offline |
| ~3-5 pm | **final full runs, push run folders** | architecture diagram, report | **n8n demo on the college PC** |
| Evening | report sections | report sections | results, charts, compile report |
| 8 Dec morning | all: merge into `main`, viva practice, submit | | |

## Git for beginners

```bash
git clone https://github.com/065025-DA/sensor-agentic-workflow.git
cd sensor-agentic-workflow
git checkout <your-branch>
git pull                          # latest before starting
git add .
git commit -m "what you did"
git push
```

Get another member's files onto your branch: `git pull origin divisha-features-model` (or `archit-analysis-agents`).
Merging on 8 Dec: on GitHub open a **Pull request** from each branch into `main` and click **Merge**.
