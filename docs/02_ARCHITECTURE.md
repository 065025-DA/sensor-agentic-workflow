# 02. Architecture

## 2.1 Goal

The brief asks for an agentic workflow, **using KNIME as the data-processing and model-development engine**, that:

1. takes sensor data as input,
2. examines it,
3. decides how to analyse and model it ("is z-score good enough or need FFT"),
4. guides the data-modelling engine to that strategy,
5. develops the model and analyses the data,
6. decides on suitable actions,
7. acts.

## 2.2 The five agents and the three KNIME workflows

| # | Agent (crewAI) | Brief verb | KNIME workflow it drives | Decided by | Output |
|---|---|---|---|---|---|
| 1 | Data Inspector | takes input, examines | `01_feature_engine`: Column Filter, Row Filter (start-up), Math Formula (window_id), GroupBy (speed, RMS), Python Script (FFT), Joiner | rule (data complete?) | `01_data_inspector.md` |
| 2 | Strategy Advisor | decides how to analyse; **guides the engine** | writes `control.csv`, read by `02_analysis_engine` (Table Row to Variable → Rule Engine) | **Jev model**: `zscore` or `fft` per thread (rule fallback) | `02_strategy_advisor.md` + `control.csv` |
| 3 | Signal Analyst | model developed, data analysed | `02_analysis_engine`: k-Means states, GroupBy per-state statistics, Math Formula z-scores, Rule Engine flags, Random Forest Predictor. `03_model_training` trains the Random Forest. | the method chosen in step 2 | `03_signal_analyst.md`, `window_results.csv`, plots |
| 4 | Decision Maker | takes decisions | none (reads KNIME's results) | **Jev model**: operating state, P(unbalanced), severity | `04_decision_maker.md` |
| 5 | Action Officer | decides actions, acts | none | thresholds on the Jev probability | `05_action_officer.md`, ticket, `actions_log.csv`, JSON for n8n |

## 2.3 Why this split

- **KNIME computes.** Every number comes from a KNIME node and can be inspected by opening the node. This is the engine the brief names.
- **The Jev model decides.** Each decision is typed: one of two methods, yes/no, a level from 0 to 4. A decision model returns a calibrated probability for each answer in one pass, which a threshold can act on.
- **crewAI agents examine, steer and explain.** They read KNIME's outputs, write KNIME's instructions (`control.csv`), and record the reasoning a reviewer reads. The task prompt forbids inventing numbers.
- **n8n automates.** It starts runs and routes the result.

## 2.4 How Python and KNIME talk

All exchange goes through one folder, `knime_io/`:

| File | Written by | Read by |
|---|---|---|
| `current_input.csv`, `current_baseline.csv` | Python (copies the chosen dataset files) | KNIME 01 |
| `features_input.csv`, `features_baseline.csv` | KNIME 01 | Python agents, KNIME 02 |
| `control.csv` | **Strategy Advisor agent** | KNIME 02 (Rule Engine nodes) |
| `window_results.csv`, `states.csv` | KNIME 02 | Signal Analyst, Decision Maker |
| `features_level_0..4.csv` | Python (copies of KNIME 01 output per file) | KNIME 03 |
| `severity_rf_model.zip`, `model_accuracy.csv`, `confusion_matrix.csv` | KNIME 03 | KNIME 02, Python report |

Python starts KNIME **headless** with KNIME's batch application:

```
knime.exe -nosplash -reset -nosave -consoleLog
          -application org.knime.product.KNIME_BATCH_APPLICATION
          -workflowDir=<workspace>\sensor_project\02_analysis_engine
          -data=<project>\knime_io\batch_workspace
```

and waits until the expected output files are fresh. `-data` points at a separate workspace so the batch run works even while the KNIME window is open. A manual mode (Python asks you to press "Execute all" and waits for the fresh output files) is the fallback.

Using a control file instead of command-line workflow variables keeps the KNIME side simple: workflow variables need KNIME's classic interface in version 5, whereas a CSV Reader plus Table Row to Variable works in the standard interface.

## 2.5 Data flow

```
CSV (4096 Hz)
  KNIME 01: drop first 40960 rows (10 s start-up) -> window_id = floor(row / 8192)
            -> GroupBy: mean RPM, std RPM, std per thread (= RMS)
            -> Python Script: FFT per window -> 1x, 2x amplitude, periodicity -> Joiner
  Agents:   evidence (periodicity, corr(RMS, RPM)) -> Jev -> control.csv
  KNIME 02: k-Means on baseline RPM (3 states) -> per-state mean/std (GroupBy)
            -> Cluster Assigner on input -> Joiner -> z = (x - mean) / std (Math Formula)
            -> Rule Engine: flag = z > 3 using the method in control.csv
            -> Random Forest Predictor: severity level
  Agents:   anomaly rates -> Jev decision -> action -> n8n
```

## 2.6 Design choices (and the alternatives rejected)

| Choice | Why | Alternative rejected |
|---|---|---|
| 2-second windows (8192 rows) | speed is nearly constant inside one window, so the FFT peak stays sharp; 0.5 Hz resolution | whole-file FFT: smears all speeds together |
| RMS via GroupBy standard deviation | native KNIME node; the RMS of a mean-removed signal equals its standard deviation | a Python node for everything: hides KNIME's role |
| FFT in KNIME's Python Script node (NumPy) | KNIME's core nodes have no FFT; this keeps the FFT inside KNIME with code that can be explained line by line | community signal-processing extension: extra install and less transparent |
| k-Means speed states | the brief's "different states are not anomalies" | one global baseline: every fast window looks faulty |
| z-score of RMS and of the 1x peak | the same statistic, so the comparison isolates the effect of the FFT | separate models per method |
| One-sided test (z > 3) | unbalance only adds vibration | two-sided: more false alarms |
| Method chosen per thread | the brief: "take different threads ... and analyse it" | one method for all sensors |
| control.csv to steer KNIME | works in KNIME 5's standard interface; easy to show and explain | workflow variables (need the classic interface) |
| Random Forest with block split | numeric features, no scaling, interpretable; block split avoids near-duplicate leakage and covers all speeds | neural network; random split |
| Rule fallbacks | a demo must not fail if Ollama is down; logs record which source decided | crash when the model is missing |
| Flask API between n8n and Python | works with n8n on any install | n8n running commands directly |

## 2.7 Fallback rules (used only when the Jev model is unreachable)

- **Strategy:** FFT if periodicity >= 0.20 or |corr(RMS, RPM)| >= 0.50, otherwise z-score.
- **P(unbalanced):** min(1, anomaly_rate / 0.5).
- **Severity:** median of KNIME's Random Forest predictions, otherwise bands on the anomaly rate (0.1 / 0.3 / 0.5 / 0.8).
- **Operating state:** the most common state among the windows.

## 2.8 Actions

| Level | Condition | What happens |
|---|---|---|
| NORMAL | P < 0.30 | logged in `actions_log.csv`; n8n "NORMAL log" branch |
| WATCH | 0.30 <= P < 0.70, or P >= 0.70 with severity below "high" | maintenance ticket, re-check within 24 h; n8n "WATCH notice" |
| CRITICAL | P >= 0.70 and severity "high" or "severe" | urgent ticket: stop, re-balance, check bearing; n8n "CRITICAL alert" |
