# 09. Requirements checklist (brief to evidence)

Tick each line before submitting. The **Evidence** column says where an examiner can verify it.

## Objective

| # | Requirement in the brief | Where it is met | Evidence | Done |
|---|---|---|---|---|
| 1 | Agentic workflow using **KNIME** as data-processing and model-development engine | three KNIME workflows driven by five crewAI agents | `knime/workflows/*.knwf`, screenshots, `docs/02` | [ ] |
| 2 | Takes sensor data as input | Python passes the file; KNIME 01 reads and processes it | `01_data_inspector.md` | [ ] |
| 3 | Examines it | Data Inspector reviews KNIME's feature tables | `01_data_inspector.md` | [ ] |
| 4 | Decides how to analyse and model it | Strategy Advisor: evidence + Jev decision per thread | `02_strategy_advisor.md` | [ ] |
| 5 | **Guides the data-modelling engine** ("z-score good enough or need FFT") | decision written to `control.csv`; KNIME Rule Engine nodes flag with the chosen method | `control.csv` in each run folder, Rule Engine screenshot | [ ] |
| 6 | Model developed, data analysed | KNIME: k-Means states, z-scores, FFT features, Random Forest (Learner, Predictor, Scorer) | `03_signal_analyst.md`, `severity_model_report.md`, Scorer view | [ ] |
| 7 | Takes decisions for suitable actions | Decision Maker (Jev) + action thresholds | `04_decision_maker.md` | [ ] |
| 8 | Acts | ticket, `actions_log.csv`, n8n alert branch | `05_action_officer.md`, `MAINTENANCE_TICKET_*.md`, n8n screenshot | [ ] |

## Project content

| # | Requirement | Where it is met | Evidence | Done |
|---|---|---|---|---|
| 9 | Different threads / features of sensor data | Vibration_1, 2, 3 + RPM; method chosen per thread | `02_strategy_advisor.md` | [ ] |
| 10 | Threads can be different device states, not anomalies | KNIME k-Means speed states; every window judged against its own state; state reported separately from health | `states.png`, `docs/05` | [ ] |
| 11 | Use z-score or FFT, as decided | KNIME Math Formula z-scores; FFT in KNIME's Python Script node | `docs/13`, `docs/04` | [ ] |
| 12 | crewAI for creating agents | `src/agents.py` | agent .md files with LLM text | [ ] |
| 13 | n8n for automation | `n8n/sensor_workflow.json` + `api.py` (which runs KNIME in batch mode) | n8n screenshots | [ ] |
| 14 | Every agent's output in an .md file in a date-time stamped folder | `src/report_writer.py` | `runs/YYYY-MM-DD_HH-MM-SS/01..05_*.md` | [ ] |
| 15 | Code explainable, simple, modular, well commented | small modules, docstrings, commented FFT script, annotated KNIME nodes | all files | [ ] |
| 16 | Each Python module properly described | docstrings + module guide | `docs/08_MODULE_GUIDE.md` | [ ] |
| 17 | (FFT code explained line by line) | done anyway, since the FFT is Python code inside KNIME | `docs/04_FFT_EXPLAINED.md` | [ ] |
| 18 | See if Jev models can be used | Jev decides method + state + unbalance + severity | `docs/06`, "decided by Jev model" lines in the logs | [ ] |
| 19 | Dataset from GitHub / Kaggle / IEEE DataPort | Kaggle | `docs/03_DATASET.md` | [ ] |
| 20 | Group of three | | `docs/12_TEAM_PLAN.md`, report title page | [ ] |
| 21 | Report on Moodle by the deadline (8 December) | | `docs/11_REPORT_TEMPLATE.md` | [ ] |

## Assessment criteria

| Criterion | What earns it here |
|---|---|
| A. Overall architecture | KNIME computes, Jev decides, agents steer and explain, n8n automates; control-file link from agent to KNIME; fallbacks. `docs/02` |
| B. Dataset selected | Fraunhofer data with labelled severity levels and changing states; alternatives compared. `docs/03` |
| C. Explainability of code | annotated KNIME nodes (right-click → New annotation on each node), commented scripts, line-by-line FFT doc, module guide, three-part agent logs |
| D. Utility of designed application | detects unbalance at changing speeds, separates state from fault, raises tickets and alerts automatically; batch table proves it against the truth |
| E. Your capability to explain the code | `docs/10_VIVA_PREP.md`; each member presents one area |

## Before submission

- [ ] KNIME workflows exported to `knime/workflows/` and pushed
- [ ] every KNIME node has a short label (double-click the text under a node) saying what it does
- [ ] `python main.py train-model` and `python main.py batch` run on the **real** data in batch or manual mode (logs must not say SIMULATED)
- [ ] one run with crewAI LLM ON and Jev ON
- [ ] results copied to `results/` and pushed
- [ ] screenshots: three KNIME workflows, Scorer view, n8n canvas and executions
- [ ] report in impersonal past tense
