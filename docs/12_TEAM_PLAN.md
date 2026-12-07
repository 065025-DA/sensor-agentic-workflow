# 12. Team plan (submission 8 December)

Order: **Divisha → Archit → Sana**. Everyone starts in the morning on the sample data; only the real-data steps wait on each other.

## Divisha (college computer): data, FFT and model
**Branch:** `divisha-features-model`

| Task | Importance | Time |
|---|---|---|
| Setup on the college PC: Python, KNIME + Python extension (portable ZIP if installing is blocked), clone, Kaggle data in `data/raw/` | supporting | 1 h |
| **KNIME `01_feature_engine`** with the **FFT** (Python Script node), `docs/13` section 13.1 | **core** | 2 h |
| **Run 01 on all five real files** (`python main.py train-model` does this), then `python main.py share` and push `shared/` | **core**: everyone depends on it | 0.5 h |
| **KNIME `03_model_training`**: Random Forest on real data (section 13.2) | **core** | 1.5 h |
| Label every node, export `.knwf` to `knime/workflows/`, push | supporting | 0.5 h |
| Report: Dataset, Windowing and FFT, Severity model | supporting | 1 h |

**Viva:** dataset choice, RMS = standard deviation, FFT line by line (`docs/04`), Random Forest and block split.

**Push before leaving the college PC, every time** (lab computers may be wiped).

## Archit (8 GB laptop): analysis engine and agents
**Branch:** `archit-analysis-agents`

| Task | Importance | Time |
|---|---|---|
| **KNIME `02_analysis_engine`** (section 13.3): states, z-scores, Rule Engine applying the agent's decision | **core** | 2 h |
| **Agents 1-4 + Jev**: Ollama `llama3.2` + **`tev1:0.8b`**, `.env` (`JEV_MODEL=tev1:0.8b`), KNIME link | **core** | 2 h |
| **Final runs** on Divisha's real features: `python main.py batch --reuse-features`, plus one run with LLM + Jev ON | **core** | 1 h |
| Architecture diagram (draw.io); label nodes in 02 | supporting | 0.5 h |
| Report: Architecture, Speed states and z-scores, Agents and Jev | supporting | 1 h |

**8 GB settings:** `-Xmx4g` in `knime.ini`; close Chrome during runs; always use `--reuse-features` (the raw CSVs are never needed on this laptop).

**Viva:** architecture, how agents steer KNIME via `control.csv`, Jev, states vs anomalies.

## Sana: actions, automation and results
**Branch:** `sana-actions-automation`

| Task | Importance | Time |
|---|---|---|
| **Action Officer (agent 5)**: `src/actions.py` NORMAL / WATCH / CRITICAL thresholds, ticket, action log; justify the thresholds | **core** | 1 h |
| **Build the n8n workflow from scratch** + Gmail alert (`docs/07`), export to `n8n/sensor_workflow.json` | **core** (required tool) | 2 h |
| Results analysis: z-score vs FFT table, 2 charts, Results and Discussion | supporting | 1.5 h |
| Fresh-clone test + cross-check of KNIME's FFT numbers against `reference_python/` | supporting | 0.5 h |
| Compile the report, references, viva sheet | supporting | 1 h |

**Viva:** how a probability becomes an action, the 0.30 / 0.70 thresholds, n8n end to end.

## Dependencies

```
Divisha: 01 on real data + model -> push shared/ (by about 1 pm)
        -> Archit: final runs (--reuse-features)
              -> Sana: results analysis, n8n test on real results, report
```

Everything else runs in parallel from the morning (sample data: `python main.py make-sample`; KNIME simulator: `--knime-mode simulate`).

## Timeline

| When | Divisha (college PC) | Archit | Sana |
|---|---|---|---|
| Morning | setup, build 01 | install, build 02 on sample data | Action Officer + n8n on sample data |
| **By 1 pm** | **push real features + model** | | |
| Afternoon | 03 on real data, push | final runs with `--reuse-features` | n8n on real results |
| Evening | report sections | report sections | results, charts, compile report |
| 8 Dec morning | all: merge into `main`, viva practice, submit | | |

## Git for beginners

```bash
git clone https://github.com/065025-DA-/sensor-agentic-workflow.git
cd sensor-agentic-workflow
git checkout <your-branch>        # e.g. git checkout archit-analysis-agents
git pull                          # get the latest before starting
# ...work...
git add .
git commit -m "what you did"
git push
```

To get Divisha's shared files on your branch: `git pull origin divisha-features-model`.

Merging on 8 Dec: on GitHub, open a **Pull request** from each branch into `main` and click **Merge**.
