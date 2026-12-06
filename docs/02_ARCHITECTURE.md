# 02. Architecture

## 2.1 Goal

The brief asks for an agentic workflow that:

1. takes sensor data as input,
2. examines it,
3. decides how to analyse and model it (for example "is z-score good enough or is FFT needed"),
4. guides the data-modelling engine to that strategy,
5. develops the model and analyses the data,
6. decides on suitable actions,
7. acts.

Each of the seven verbs maps to a step below.

## 2.2 The five agents

| # | Agent | Brief verb | Python does | Decided by | Output |
|---|---|---|---|---|---|
| 1 | Data Inspector | takes input, examines | load, quality checks, profile (`data_loader.py`) | rule (data complete?) | `01_data_inspector.md` |
| 2 | Strategy Advisor | decides how to analyse, guides the engine | windows, speed states (KMeans), periodicity and speed dependence per thread (`windowing.py`, `states.py`, `strategy.py`) | **Jev model**: `zscore` or `fft` per thread (rule fallback) | `02_strategy_advisor.md` |
| 3 | Signal Analyst | model developed, data analysed | z-scores of RMS (time domain) and of the FFT 1x peak (frequency domain) against the healthy baseline of the same state (`zscore_analysis.py`, `fft_analysis.py`), Random Forest severity (`severity_model.py`) | the method chosen in step 2 | `03_signal_analyst.md` + plots + `features.csv` |
| 4 | Decision Maker | takes decisions | builds a text "state" from the step 3 numbers | **Jev model**: operating state (choice), unbalanced (yes/no probability), severity (score 0 to 4) | `04_decision_maker.md` |
| 5 | Action Officer | decides actions, acts | maintenance ticket, `actions_log.csv`, JSON to n8n (`actions.py`) | thresholds on the Jev probability | `05_action_officer.md` |

## 2.3 Why three kinds of "intelligence"?

- **Python computes.** Numbers such as an FFT amplitude must be exact and reproducible. An LLM must never invent them.
- **The Jev model decides.** Every decision in this workflow is typed: one of two methods, yes/no, a level from 0 to 4. A decision model returns a calibrated probability for each answer in one pass, which a threshold can act on. A text LLM would return a sentence that has to be parsed and has no calibrated confidence.
- **crewAI agents explain.** Each agent receives the facts (JSON) and the decision, and writes the reasoning a human reviewer reads. The task prompt forbids inventing numbers.

This split keeps the system explainable (assessment criteria C and E): any number in a report can be traced to one Python function.

## 2.4 Data flow

```
CSV (4096 Hz)
  -> skip first 10 s (motor start-up)
  -> 2-second windows (8192 samples each)
  -> per window: mean RPM, and per thread: RMS, FFT amplitude at 1x and 2x, periodicity
  -> KMeans on baseline RPM: low / medium / high speed states
  -> baseline statistics per state (mean, std of RMS and of 1x amplitude)
  -> z-score of every input window against its own state
  -> flag windows with z > 3 using the method chosen for that thread
  -> anomaly rate -> Jev decision -> action
```

## 2.5 Design choices (and the alternatives rejected)

| Choice | Why | Alternative rejected |
|---|---|---|
| 2-second windows | speed is nearly constant inside one window, so the FFT peak stays sharp; 0.5 Hz resolution is fine for 17 to 32 Hz rotation | whole-file FFT: smears all speeds together |
| Speed states with KMeans | the brief's "different states are not anomalies" | one global baseline: every fast window looks faulty (the `anomaly_rate_global_z` column shows this) |
| z-score on both RMS and the 1x peak | the same simple statistic, so the comparison isolates the effect of the FFT | separate anomaly models per method: harder to explain |
| One-sided test (z > 3) | unbalance only adds vibration | two-sided: more false alarms |
| Strategy decided per thread | the brief: "take different threads ... and analyse it" | one method for all sensors |
| Rule fallbacks | a live demo must not fail if Ollama is down; the .md always records which source decided | crash when the model is missing |
| Flask API between n8n and Python | works with n8n on any install (npx or Docker); the n8n Execute Command node may be disabled on newer n8n versions and does not work from Docker | n8n running Python directly |
| Random Forest severity model | handles numeric features, no scaling, gives feature importances | neural network: less explainable for the viva |
| Block train/test split | the speed ramps during a file, so a first-70% split would test on unseen speeds; random splits leak near-identical windows | random split |

## 2.6 Fallback rules (used only when the Jev model is unreachable)

- **Strategy:** FFT if periodicity >= 0.20 or |corr(RMS, RPM)| >= 0.50, otherwise z-score.
- **P(unbalanced):** min(1, anomaly_rate / 0.5). If half the windows are unusual, the probability is 1.
- **Severity:** the Random Forest's median predicted level if trained, otherwise bands on the anomaly rate (0.1 / 0.3 / 0.5 / 0.8).
- **Operating state:** the most common state among the windows.

## 2.7 Actions

| Level | Condition | What happens |
|---|---|---|
| NORMAL | P < 0.30 | logged in `actions_log.csv`; n8n "NORMAL log" branch |
| WATCH | 0.30 <= P < 0.70, or P >= 0.70 with severity below "high" | maintenance ticket, re-check within 24 h; n8n "WATCH notice" |
| CRITICAL | P >= 0.70 and severity "high" or "severe" | urgent ticket: stop, re-balance, check bearing; n8n "CRITICAL alert" (connect a Gmail or Slack node) |
