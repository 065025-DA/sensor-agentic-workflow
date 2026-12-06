# 09. Requirements checklist (brief to evidence)

Tick each line before submitting. The **Evidence** column says where an examiner can verify it.

## Objective

| # | Requirement in the brief | Where it is met | Evidence | Done |
|---|---|---|---|---|
| 1 | Agentic workflow with KNIME "or otherwise" as the data-processing and model-development engine | SciPy + scikit-learn engine in `src/`, driven by five agents | `src/pipeline.py`, README architecture | [ ] |
| 2 | Takes sensor data as input | `data_loader.load_sensor_file` | `01_data_inspector.md` | [ ] |
| 3 | Examines it | profile + quality checks | `01_data_inspector.md` | [ ] |
| 4 | Decides how to analyse and model it | Strategy Advisor: evidence + Jev decision per thread | `02_strategy_advisor.md` | [ ] |
| 5 | Guides the engine to the strategy ("z-score good enough or need FFT") | the chosen method sets which flags drive the decision | `03_signal_analyst.md` (`method` per thread) | [ ] |
| 6 | Model developed, data analysed | KMeans states, z-scores, FFT, Random Forest severity model | `models/severity_model_report.md`, `features.csv`, plots | [ ] |
| 7 | Takes decisions for suitable actions | Decision Maker (Jev) + action thresholds | `04_decision_maker.md` | [ ] |
| 8 | Acts | ticket, `actions_log.csv`, n8n alert branch | `05_action_officer.md`, `MAINTENANCE_TICKET_*.md`, n8n screenshot | [ ] |

## Project content

| # | Requirement | Where it is met | Evidence | Done |
|---|---|---|---|---|
| 9 | Different threads / features of sensor data | Vibration_1, 2, 3 + RPM, method chosen per thread | `02_strategy_advisor.md` | [ ] |
| 10 | Threads can be different device states, not anomalies | KMeans speed states; each window judged against its own state; state reported separately from health | `states.png`, `anomaly_rate_global_z` vs state-aware rates, `docs/05` | [ ] |
| 11 | Use z-score or FFT, as decided | both implemented, decision recorded | `src/zscore_analysis.py`, `src/fft_analysis.py` | [ ] |
| 12 | crewAI for creating agents | `src/agents.py` (Agent, Task, Crew) | agent .md files showing LLM text | [ ] |
| 13 | n8n for automation | `n8n/sensor_workflow.json` + `api.py` | n8n screenshots | [ ] |
| 14 | Every agent's output saved as an .md file in a date-time stamped folder | `src/report_writer.py` | `runs/YYYY-MM-DD_HH-MM-SS/01..05_*.md` | [ ] |
| 15 | Code explainable, simple, modular, well commented | small modules, docstrings, comments | all `src/*.py` | [ ] |
| 16 | Each Python module properly described | module docstrings + module guide | `docs/08_MODULE_GUIDE.md` | [ ] |
| 17 | If KNIME is replaced: scikit-learn + SciPy, and explain the FFT code line by line | `scipy.fft`, `sklearn` | `docs/04_FFT_EXPLAINED.md` | [ ] |
| 18 | See if Jev models can be used | Jev decides method + state + unbalance + severity | `docs/06_JEV_MODELS.md`, "decided by Jev model" lines | [ ] |
| 19 | Dataset from GitHub / Kaggle / IEEE DataPort (open access) | Kaggle | `docs/03_DATASET.md` | [ ] |
| 20 | Group of three | | `docs/12_TEAM_PLAN.md`, report title page | [ ] |
| 21 | Report submitted on Moodle by the deadline | | `docs/11_REPORT_TEMPLATE.md` | [ ] |

## Assessment criteria

| Criterion | What earns it here |
|---|---|
| A. Overall architecture | compute / decide / explain split; five agents mapped to the brief's verbs; fallbacks; n8n + API. `docs/02_ARCHITECTURE.md` |
| B. Dataset selected | Fraunhofer data with labelled severity levels and changing states; alternatives compared. `docs/03_DATASET.md` |
| C. Explainability of code | docstrings, line comments, line-by-line FFT doc, module guide, three-part agent logs |
| D. Utility of designed application | detects real unbalance at changing speeds, separates state from fault, issues tickets and alerts automatically; batch table proves it against the truth |
| E. Your capability to explain the code | `docs/10_VIVA_PREP.md`; every member presents one area |

## Before submission

- [ ] Run `python main.py batch` on the **real** data (not `data/sample`)
- [ ] Copy `runs/batch_results.md`, one full run folder per action level, and `models/severity_model_report.md` into `results/` and push
- [ ] At least one run with crewAI LLM ON and Jev ON (shown in `00_run_summary.md`)
- [ ] n8n screenshots in the report
- [ ] Report written in impersonal past tense
