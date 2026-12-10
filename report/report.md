::: {custom-style="Report Title"}
Agentic Sensor Data Workflow Project Report
:::

::: {custom-style="Report Subtitle"}
State-Aware Unbalance Detection in Rotating-Shaft Vibration Data with KNIME, crewAI Agents, Jev Decision Models and n8n
:::

::: {custom-style="Title Line"}
Submitted for: Fraud Analytics and Anomaly Detection
:::

::: {custom-style="Title Line"}
Submitted to: Prof. Ashok Harnal
:::

::: {custom-style="Title Line"}
Group 6: Sana Anand (065046), Divisha Agarwal (065025), Archit Mathur (065012)
:::

::: {custom-style="Title Line"}
GitHub: https://github.com/065025-DA/sensor-agentic-workflow
:::

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# 1. Objective

As per the assignment brief, this project involved building an agentic workflow, with KNIME Analytics Platform as the
data-processing and model-development engine, that took sensor data as input, examined it, decided how to analyse and
model it ("is the z-score good enough, or is an FFT needed?"), guided the data-modelling engine to that strategy,
developed the model and analysed the data, decided on suitable actions, and acted. The brief further required that
different sensor threads were treated separately, that different device states were not mistaken for anomalies, that
crewAI was used for the agents and n8n for automation, that every agent's output was saved as a Markdown file in a
date-and-time-stamped folder, that the code was simple, modular and commented (with the FFT explained line by line),
that the use of Jev decision models was examined, and that the system was built with the Superpowers skills. This
report documents the dataset, the design, the KNIME workflows, the agents, the results on the real data, the
automation, the problems encountered and solved, and the evidence that every step worked.

# 2. The Project at a Glance

In short: a vibration dataset from a rotating shaft was chosen in which a small weight made the shaft unbalanced at
four strengths, and in which the machine ran at changing speeds, so that "running faster" and "being faulty" could be
confused. KNIME was used as the engine: one workflow cut each 28-minute recording into 2-second windows and computed,
for each of the three vibration sensors, the overall vibration level and, with a Fast Fourier Transform, the size of the
once-per-turn vibration that an unbalance causes; a second workflow trained a Random Forest model that estimated the
unbalance level of every window; a third workflow sorted the windows into speed states and compared every window only
with healthy windows of the same speed. On top of KNIME, five crewAI agents did the thinking: the first checked the
data, the second chose for each sensor between the simple z-score and the FFT and wrote that choice into a control file
that steered KNIME, the third read KNIME's results, the fourth decided how likely and how severe an unbalance was, and
the fifth acted by writing a maintenance ticket and a log line. Every agent wrote its reasoning into a Markdown file
in a time-stamped folder. Jev decision models were tried for the decisions and, where they could not be used, clearly
labelled rules took over. Finally, n8n automated the whole chain: one click (or a timer) started a run, and a CRITICAL
result sent an e-mail alert. On the five real test files the workflow decided NORMAL, NORMAL, WATCH, CRITICAL and
CRITICAL for the five unbalance levels, which is the expected pattern, and the Random Forest recognised the true level
of every file. Along the way several real problems were found and fixed, among them a KNIME run that "finished"
before KNIME had started, file paths that did not work across Windows and Linux, and an e-mail blocked by a college
firewall. Each step below is explained with a screenshot as evidence.

# 3. Dataset

## 3.1 Source

The dataset "Vibration Measurements on a Rotating Shaft at Different Unbalance Strengths" was used. It was created by
Mey, Neudeck, Schneider and Enge-Rosenblatt at Fraunhofer IIS/EAS, Dresden, and published under the CC BY 4.0 licence
(reference 2). It was downloaded from the Kaggle mirror (reference 3). The measurements are described in Mey et al.,
IEEE ETFA 2020 (reference 1).

The rig consisted of an electronically commutated DC motor driving a shaft through a roller bearing. Unbalance was
created by small weights fixed at different radii on a holder on the shaft. Three vibration sensors were recorded at
4096 samples per second, together with the motor speed, while the speed was varied during each recording. Each file
contained the columns `V_in` (controller input voltage), `Measured_RPM`, `Vibration_1`, `Vibration_2` and
`Vibration_3`.

## 3.2 Files used

The five evaluation ("E") files were used, one per unbalance level. The development ("D") files, about 107 minutes
each, were not used, to keep memory needs within the limits of the computers available.

| File | Unbalance | Radius (mm) | Mass (g) | Rows | Length | 2-s windows | Speed after start-up (RPM) |
|---|---|---|---|---|---|---|---|
| 0E | none (healthy) | - | - | 6,893,567 | 28.05 min | 836 | 1024-1960 |
| 1E | slight | 14 | 3.281 | 6,905,907 | 28.10 min | 838 | 1028-1964 |
| 2E | moderate | 18.5 | 3.281 | 6,889,471 | 28.03 min | 835 | 1021-1959 |
| 3E | high | 23 | 3.281 | 6,901,759 | 28.08 min | 837 | 1021-1955 |
| 4E | severe | 23 | 6.614 | 6,914,047 | 28.13 min | 838 | 1028-1964 |

In total 34.5 million rows (2.45 GB) were processed into 4,184 windows of 2 seconds. In every file the speed rose from
about 1050 to about 1920 RPM and then started a second rise from about 1220 RPM, so every speed was observed at every
unbalance level.

## 3.3 Data quality

Three irregularities were found while inspecting the raw files:

- In every file, `Measured_RPM` read -240,000,000 for one second (rows 8191-12286). These rows lay within the 10-second
  start-up period and were removed by the start-up filter.
- The last row of 1E was incomplete (missing `Measured_RPM` and `Vibration_3`). It fell in the incomplete last window,
  which was discarded.
- In 2E, `Measured_RPM` was stuck at 3015.1 for one second (window 618), so that window's 1x amplitude was computed at
  the wrong frequency. This affected 1 of 4,184 windows (0.02 %) and was left in the data as a known limitation.

## 3.4 Why the dataset fitted the brief

| Requirement | How the dataset met it |
|---|---|
| Different threads of sensor data | Three vibration sensors formed three threads, with the speed as an additional feature. |
| Threads denoting different states, none of them anomalous | The speed varied between about 1020 and 1960 RPM in every file. Low and high speed were both healthy states with different vibration levels. |
| Anomalies to detect | Four unbalance strengths with known labels allowed every detection to be checked against the truth. |
| "Is the z-score good enough or is an FFT needed?" | Unbalance acts once per revolution, at the rotation frequency (the 1x peak). Because the overall vibration level also rose with speed, a plain z-score on the level was confounded by speed, whereas the FFT isolated the 1x peak. |
| FFT feasible | At 4096 Hz the spectrum extended to 2048 Hz, far above the rotation frequencies of 17-33 Hz, so aliasing could not occur. |
| Explainable | "A heavier weight produces a stronger once-per-turn wobble" requires no specialist background. |

Four alternatives were rejected: the CWRU bearing data (bearing fault frequencies need engineering background and the
files are in MATLAB format), a UCI fan accelerometer set (sampled at only 50 Hz, so the FFT would alias), a power-grid
oscillogram set (only about 1 % of the files labelled) and the Kaggle pump sensor data (one reading per minute).

## 3.5 Speed states in the data

The healthy file showed why the speed had to be taken into account. KNIME's k-Means node split the windows of 0E into
three speed states, and within the healthy file the median vibration level (RMS) of sensor 1 rose from 0.0019 in the
low-speed state to 0.0054 in the medium and 0.0094 in the high-speed state, about five times higher, without any fault.

![KNIME's k-Means speed states. Left: every window's mean speed falls clearly into one of three states (centres 1189, 1473 and 1778 RPM). Right: all five files have nearly the same number of windows in each state, so a higher anomaly rate in 3E or 4E cannot come from the machine simply running at a different speed.](results/figures/speed_states.png){width=95%}

# 4. System Architecture

The system was built in three layers. KNIME did all the data processing and model development in three workflows:
`01_feature_engine` (windows and features), `02_analysis_engine` (speed states, z-scores, flags and the severity
prediction) and `03_model_training` (the Random Forest). Python ran the five crewAI agents in a fixed order; the agents
read KNIME's outputs and steered KNIME through one control file, `knime_io/control.csv`, which held the method chosen
for each sensor and the z-score threshold. KNIME read that row with a Table Row to Variable node, and Rule Engine nodes
applied it. Jev decision models answered the typed decisions with probabilities; where they were not available, labelled
rules decided instead. A small Flask web service, `api.py`, exposed the whole run at `POST /run`, so that n8n could start
it, read the decision and route the action. Every run wrote its five agent logs, the decision and the plots into a
folder named after the date and time of the run.

![Architecture of the agentic workflow: KNIME as the engine, five crewAI agents steering it through control.csv, Jev decision models for the typed decisions, and n8n for the automation.](report/figures/architecture.png){width=100%}

# 5. Feature Engineering in KNIME (Workflow 01)

## 5.1 The "Window Features" component

Feature extraction was carried out in KNIME Analytics Platform 5.12 in the workflow `01_feature_engine`. Two CSV
Reader nodes read the file under analysis (`current_input.csv`) and the healthy baseline (`current_baseline.csv`,
file 0E). Each was passed through an identical component, "Window Features", and the results were written by two CSV
Writer nodes to `features_input.csv` and `features_baseline.csv`.

![Top level of the KNIME workflow 01_feature_engine: two CSV Readers, two copies of the "Window Features" component and two CSV Writers.](results/screenshots/knime/workflow_01_feature_engine.png){width=95%}

Inside the component, the nodes worked as follows:

1. **Column Filter:** `Measured_RPM` and the three vibration columns were kept; `V_in` was excluded.
2. **Row Filter (start-up):** only rows after row 40960 were kept, which removed the first 10 seconds
   (10 s x 4096 samples/s) during which the motor was starting.
3. **Math Formula (window number):** `floor($$ROWINDEX$$ / 8192)` was appended as `window_id`, so each block of 8192
   rows (2 seconds) received the same number.
4. **GroupBy (speed and RMS per window):** the mean, standard deviation and count of `Measured_RPM` and the standard
   deviation of each vibration column were computed per window. The standard deviation of a signal equals the RMS of
   the signal after its mean has been removed, so this native node produced the vibration level of each window.
5. **Column Renamer:** the columns were renamed to `rpm_mean`, `rpm_std`, `n_samples` and `Vibration_1_rms` to
   `Vibration_3_rms`.
6. **Row Filter (complete windows):** only windows with exactly 8192 samples were kept.
7. **Python Script (FFT features):** KNIME's core node set contains no FFT node, so the FFT was computed in KNIME's
   Python Script node with NumPy, using `knime/scripts/fft_features.py` (explained line by line in Appendix A).
8. **Joiner:** the speed and RMS table and the FFT table were combined on `window_id`.
9. **Column Filter:** `n_samples` was removed.

![Inside the "Window Features" component of workflow 01: filters, window numbering, GroupBy for speed and RMS, the Python Script node for the FFT, and the Joiner.](results/screenshots/knime/workflow_01_window_features_inside.png){width=100%}

The output contained 15 columns per window: `window_id`, `rpm_mean`, `rpm_std` and, for each of the three threads, the
RMS, the 1x amplitude, the 2x amplitude and the periodicity. The number of windows per file equalled
floor((rows - 40960) / 8192) exactly (836, 838, 835, 837 and 838), which confirmed that every complete window was kept.

## 5.2 The FFT steps

For each window and each vibration thread, the 8192 samples were processed in six steps:

1. **Mean removal:** the average was subtracted, so that a constant sensor offset did not appear as a peak at 0 Hz.
2. **Hann window:** the samples were multiplied by a Hann taper, which falls smoothly to zero at both ends and reduces
   spectral leakage, the smearing of a peak into neighbouring frequencies caused by cutting the signal into pieces.
3. **Real FFT:** `numpy.fft.rfft` gave 4097 values for the frequencies 0, 0.5, ..., 2048 Hz (resolution
   4096 / 8192 = 0.5 Hz).
4. **Amplitude scaling:** the magnitudes were multiplied by 2 and divided by the sum of the Hann weights, so that a sine
   wave of amplitude A appeared as a peak of height A.
5. **Rotation frequency:** f_rot = mean `Measured_RPM` / 60 (about 17 to 33 Hz).
6. **Features:** the 1x amplitude (tallest peak within ±1 Hz of f_rot, the unbalance indicator), the 2x amplitude
   (within ±1 Hz of 2 x f_rot) and the periodicity (share of the spectral energy within ±1 Hz of 1x, 2x and 3x f_rot).

## 5.3 Verification of the FFT

Before the workflow was built, the FFT functions were tested with 11 automated tests (`tests/test_fft_features.py`),
written test-first. The tests used signals with known answers: a sine of amplitude 2.0 at 25 Hz was recovered as 2.0
within 1 %; two sines were both recovered; a constant offset left no peak at 0 Hz; a sine lying between two bins was
still found; a pure tone had a periodicity of 1.0 and random noise below 0.05. To show that the tests could detect
errors, eight deliberate faults (for example removing the mean subtraction or the factor 2) were introduced one at a
time, and every fault was detected. The script stored in the KNIME node was identical to the tested script.

## 5.4 What the features showed

At similar speeds the 1x amplitude increased with the unbalance level. The median `Vibration_1_amp_1x` in the
1300-1600 RPM band was:

| Level | 0E | 1E | 2E | 3E | 4E |
|---|---|---|---|---|---|
| Median 1x amplitude | 0.0015 | 0.0016 | 0.0030 | 0.0061 | 0.0138 |

The severe unbalance (4E) therefore produced about nine times the 1x amplitude of the healthy shaft, while the slight
unbalance (1E) was almost indistinguishable from it in this feature.

![The same FFT function that KNIME uses, applied to one window of 0E and one of 4E at the same speed (1769 RPM, so 1x = 29.5 Hz). The only clear peak is at the 1x rotation frequency; its height for sensor 1 is 0.0072 in 4E against 0.0014 in 0E, about five times larger, and equals the values KNIME stored for these windows.](results/figures/spectrum_0E_vs_4E.png){width=95%}

## 5.5 Cross-check of KNIME's features

To check that KNIME computed the features correctly, the first five windows of 0E were computed a second time with the
independent Python code in `reference_python/` and compared with KNIME's output using `tools/cross_check.py`
(`docs/cross_check.md`). The mean speed and the FFT 1x amplitudes of all three sensors agreed to within rounding error.
The RMS values differed by exactly 0.0061 % in every window. This difference was expected: KNIME's GroupBy node
computed the sample standard deviation (dividing by n - 1), whereas the Python code divided by n, and
√(8192/8191) - 1 ≈ 0.006 %. The cross-check therefore confirmed the KNIME feature engine.

# 6. Strategy, Speed States and Agents

## 6.1 The five agents and their logs

Five crewAI agents ran in a fixed order (`src/pipeline.py`, `src/agents.py`). Each agent received facts computed by
Python and KNIME, explained them with a local language model (llama3.2 through Ollama), and wrote a Markdown log into
the run folder, for example `runs/2026-12-09_22-23-11/`:

| # | Agent | What it did | Log file |
|---|---|---|---|
| 1 | Data Inspector | checked the input and baseline features, recorded their SHA-256 fingerprints | `01_data_inspector.md` |
| 2 | Strategy Advisor | chose z-score or FFT for each sensor and wrote the choice into `control.csv` | `02_strategy_advisor.md` |
| 3 | Signal Analyst | read KNIME's flags and reported the share of flagged windows per sensor and method | `03_signal_analyst.md` |
| 4 | Decision Maker | decided the operating state, the unbalance score and the severity | `04_decision_maker.md` |
| 5 | Action Officer | chose NORMAL, WATCH or CRITICAL and acted (ticket, log line, alert) | `05_action_officer.md` |

Every log separated the facts (a JSON block computed by code) from the agent's explanation, so that a wrong sentence
written by the language model could never change a number or a decision.

## 6.2 Strategy selection: z-score or FFT

The Strategy Advisor examined the healthy baseline (836 windows) for each sensor. The rule recommended the FFT when the
median periodicity was at least 0.20 (a rhythmic, once-per-turn signal) or when the absolute correlation between the
speed and the vibration level was at least 0.50 (a level that depends on speed, which a plain z-score would confuse
with a fault):

| Sensor | Median periodicity | Speed-RMS correlation | Choice |
|---|---:|---:|---|
| Vibration_1 | 0.016 | 0.983 | FFT |
| Vibration_2 | 0.002 | 0.968 | FFT |
| Vibration_3 | 0.109 | 0.924 | FFT |

All three sensors qualified through their speed dependence, not through periodicity. The thresholds were not changed to
force a mixed decision. To show that the agent's choice really steered KNIME, workflow 02 was executed twice on the
same 837 windows of 3E, once with the FFT for all sensors and once with only sensor 1 switched to the RMS z-score in
`control.csv` (Archit's validation run). Only sensor 1's flags changed (607 to 184 windows); sensors 2 and 3 gave
identical flags, which proved that the control file was the only thing that changed KNIME's result.

![Archit's validation run on 3E: windows flagged with the FFT for all sensors, and with sensor 1 switched to the z-score through control.csv. Only sensor 1's flags changed; the "any sensor" share therefore moved from 80.3 % to 83.2 %.](results/charts/validation_3E_fft_vs_zscore.png){width=85%}

## 6.3 Speed states and z-scores in KNIME (Workflow 02)

Workflow `02_analysis_engine` read `control.csv` and turned its row into flow variables. A k-Means node on `rpm_mean`
of the healthy baseline found three speed states (centres 1188.6, 1473.1 and 1777.7 RPM), and a Cluster Assigner put
every window of the input file into its nearest state. Two GroupBy nodes computed the healthy mean and standard
deviation of every feature in every state, and Math Formula nodes computed

z = (value - healthy mean of the same state) / healthy standard deviation of the same state

for the RMS and for the 1x amplitude of each sensor. Three Rule Engine nodes flagged a window when the z-score of the
method chosen by the agent exceeded 3. A Model Reader loaded the trained Random Forest, a Random Forest Predictor added
the predicted level, and CSV Writers saved `window_results.csv` and `states.csv`.

![Workflow 02_analysis_engine in KNIME, whole canvas (laptop run, 10 December 2026). From left to right: the control.csv reader and Table Row to Variable (top), k-Means and the state statistics, the Math Formula z-scores, the three Rule Engines steered by the agent, the Random Forest Predictor with the Model Reader below it, and the window_results.csv writer.](results/screenshots/n8n_laptop_real/04_knime_02_analysis_engine.png){width=100%}

## 6.4 The Jev decision model

Jev (TypeSafe AI, 2026) is a decision model: it does not write text, but answers typed questions about a given state
with calibrated probabilities: `choice` (pick one label), `noul` (a yes/no probability) and `score` (a level on an
ordered scale). Ollama serves open-source Jev-style models on the same interface (`POST /v1/systemone`), and the
project used them at two points: the Strategy Advisor asked a `choice` question per sensor (z-score or FFT), and the
Decision Maker asked three questions at once (the operating state as a `choice`, `unbalanced` as a `noul`, and the
severity none / slight / moderate / high / severe as a `score`). Jev was preferred to the text model for these steps
because its answer is always one of the allowed labels and comes with a probability, which the action thresholds need.
When Jev could not be reached or returned an invalid answer, documented rules decided instead, and the run logs
recorded which source had decided (`source: "rule"` or `"jev"`, with the fallback reason).

## 6.5 Troubleshooting Note: Jev on the college computer

On the college computer the Jev-style model `nimble` could not be installed (the download was blocked), so the probe
failed (`probe_http_error`) and every decision in the five final runs was made by the labelled rules: the FFT rule above
for the strategy, and for the health decision the heuristic unbalance score min(1, share of flagged windows / 0.5) with
the severity taken from the median Random Forest prediction. To check whether Jev would have decided differently, a
live run on 3E was made separately with `tev1:0.8b` (Archit, 10 December 2026). Jev chose the FFT for all three sensors
with probabilities of 0.989, 0.990 and 0.990, the same as the rules. Its first health answer was rejected by the
validator (`invalid_response`), so the rule decided (heuristic score 1.0, high, CRITICAL). The raw rejected answer was not saved; the most likely cause
was that the model returned a fractional severity score, which the validator did not accept. After the validator was
changed to accept consistent fractional scores, covered by 30 passing Jev tests, a health-only replay on the preserved 3E results returned
P(unbalanced) = 0.837 and a severity score of 2.857 (level 3, high), and proposed **CRITICAL**: the same decision as the
rule. This supported, but did not prove, the suspected cause. In that replay Jev named medium speed as the operating state although high speed was the most frequent state (the
two probabilities were nearly tied); this was recorded as a limitation. The other four files were not run live with Jev.

# 7. Severity Model in KNIME (Workflow 03)

A Random Forest classifier that predicted the unbalance level (0-4) of each 2-second window was trained in the workflow
`03_model_training`:

1. **Five CSV Readers** read `features_level_0.csv` to `features_level_4.csv`.
2. **Five Constant Value Column nodes** added the label `level` ("0" to "4").
3. **Concatenate** stacked the five tables into one table of 4,184 windows.
4. **Math Formula** computed the block number `floor($window_id$ / 15) - 3 * floor($window_id$ / 45)`, which divided
   each recording into 30-second blocks numbered 0, 1, 2, 0, 1, 2, ...
5. **Row Splitter** sent block 2 to the test set and the other blocks to the training set.
6. **Random Forest Learner** was trained with 100 trees, a fixed seed and the information gain ratio, on 13 features
   (`rpm_mean` and, per sensor, the RMS, 1x and 2x amplitudes and the periodicity).
7. **Random Forest Predictor** and **Scorer** evaluated the test set; two CSV Writers saved the confusion matrix and
   the accuracy statistics, and a **Model Writer** saved `severity_rf_model.zip` for workflow 02.

![KNIME workflow 03_model_training: five readers with their level labels, Concatenate, the block-wise Row Splitter, Random Forest Learner and Predictor, Scorer, writers and Model Writer.](results/screenshots/knime/workflow_03_model_training.png){width=100%}

A random split was not used, because neighbouring 2-second windows are almost identical and a random split would have
placed near-copies of the same moment in both sets and overstated the accuracy. Holding out every third 30-second block
kept test windows away from most of their neighbours and, because the speed ramped up during each recording, still
covered the whole speed range. The split gave 2,834 training and 1,350 test windows (270 per level).

The model reached a test accuracy of **0.976** and a Cohen's kappa of **0.970** on the 1,350 test windows.

| Level | Recall | Precision | F-measure |
|---|---|---|---|
| 0 (none) | 0.996 | 1.000 | 0.998 |
| 1 (slight) | 0.989 | 0.924 | 0.955 |
| 2 (moderate) | 0.919 | 0.969 | 0.943 |
| 3 (high) | 0.978 | 1.000 | 0.989 |
| 4 (severe) | 1.000 | 0.993 | 0.996 |

![Confusion matrix of the KNIME Random Forest on the 1,350 held-out windows: 1,318 were classified correctly; the largest confusion was 21 moderate (level 2) windows predicted as slight (level 1).](results/figures/confusion_matrix.png){width=70%}

Healthy and severe windows were almost perfectly recognised: only one of 270 healthy windows was predicted as
unbalanced, and all 270 severe windows were found. Level 2 was the hardest (recall 0.919), mostly confused with level 1.
All errors but one confused neighbouring levels, and no unbalanced window was predicted as healthy. Because level 1 was
separated from level 0 although their 1x amplitudes were almost equal, the model evidently also used the RMS and the
other features.

# 8. Decision and Action

## 8.1 The action rules

The Action Officer (`src/actions.py`) converted the unbalance score and the severity into one of three action levels:

| Level | Condition | Action carried out |
|---|---|---|
| NORMAL | score < 0.30 | one line in the action log `runs/actions_log.csv` |
| WATCH | 0.30 ≤ score < 0.70, or score ≥ 0.70 with severity below "high" | maintenance ticket (closer monitoring, balancing check at the next planned maintenance, re-run within 24 hours) and a log line |
| CRITICAL | score ≥ 0.70 and severity "high" or "severe" | urgent ticket (stop the machine at the next safe moment, re-balance the shaft, inspect the bearing), a log line and an e-mail alert through n8n |

The thresholds reflected the unequal cost of the two possible errors. A false alarm cost one inspection, whereas a
missed fault let the once-per-turn wobble wear the bearings until the machine failed. A WATCH ticket was therefore
raised early, at 0.30, because it did not stop the machine. Stopping the machine was itself costly, so CRITICAL
required both a high score (at least 0.70) and a high or severe unbalance. A value exactly on a threshold was assigned
to the higher level (`docs/action_rules.md`).

## 8.2 How the workflow acted

"Acting" consisted of three steps: a Markdown maintenance ticket was written into the run folder (WATCH and CRITICAL
only), a line was appended to the permanent action log for every run, and the decision was returned as JSON to n8n,
which sent the alert. The rules were verified by ten automated tests (`tests/test_actions.py`), covering each level,
the exact threshold values 0.30 and 0.70, a high score with only moderate severity, and the ticket and log files. Three
deliberate faults (strict instead of inclusive thresholds, "moderate" counted as high severity, a ticket written for
NORMAL) were introduced one at a time, and each was detected by a test.

# 9. Results

## 9.1 End-to-end decisions on the five real files

All five evaluation files were run on the college Windows computer on 9 December 2026: 0E to 2E with
`python main.py batch --reuse-features --knime-mode manual`, and 3E and 4E individually with the same settings
(section 9.5). In every run KNIME workflow 02 was executed in the KNIME window, the
features and the Random Forest model came from `shared/`, all five agents wrote live crewAI explanations with llama3.2,
and Jev used the labelled rule fallback (section 6.5). Because Jev was unavailable, the value that drove the action was
the **heuristic unbalance score** min(1, share of flagged windows / 0.5), not a model probability.

| File | True level | Windows | Windows flagged | RF median level | Heuristic unbalance score | Severity | Action |
|----|-----------|-------:|-------:|-------:|---------:|---------|-----------|
| 0E | 0 (none) | 836 | 0.0 % | 0 | 0.000 | none | **NORMAL** |
| 1E | 1 (slight) | 838 | 1.1 % | 1 | 0.021 | slight | **NORMAL** |
| 2E | 2 (moderate) | 835 | 46.3 % | 2 | 0.927 | moderate | **WATCH** |
| 3E | 3 (high) | 837 | 80.3 % | 3 | 1.000 | high | **CRITICAL** |
| 4E | 4 (severe) | 838 | 93.8 % | 4 | 1.000 | severe | **CRITICAL** |

The actions followed the expected pattern (0E and 1E NORMAL, 2E WATCH, 3E and 4E CRITICAL), and the Random Forest median
level equalled the true level for all five files. The input features and the model in every run had the same SHA-256
fingerprints as the files in `shared/` (recorded by the Data Inspector), so all five runs used identical inputs. Four
earlier attempts that stopped after agent 1 or 2 were not used as results (sections 9.5 and 10.4).

![Action chosen by the workflow against the true unbalance level, with the heuristic unbalance score of each file.](results/charts/decision_vs_true_level.png){width=85%}

## 9.2 Method comparison: z-score against FFT

For every file the share of windows flagged by each method was computed from KNIME's `window_results.csv` (a window
counted as flagged when any of the three sensors had z > 3 in its own speed state):

| File | z-score (RMS), any sensor | FFT (1x), any sensor | z-score, sensor 1 | FFT, sensor 1 |
|---|---:|---:|---:|---:|
| 0E | 0.2 % | 0.0 % | 0.1 % | 0.0 % |
| 1E | 11.7 % | 1.1 % | 4.8 % | 1.1 % |
| 2E | 18.9 % | 46.3 % | 0.2 % | 46.2 % |
| 3E | 38.4 % | 80.3 % | 22.0 % | 72.5 % |
| 4E | 99.8 % | 93.8 % | 99.8 % | 93.6 % |

![Share of windows flagged by the z-score of the RMS and by the FFT 1x feature, for each unbalance level (final runs).](results/charts/anomaly_rate_by_level.png){width=85%}

For moderate and high unbalance the FFT was far more sensitive: on sensor 1 it flagged 46.2 % of the 2E windows
against 0.2 % for the z-score, and 72.5 % of the 3E windows against 22.0 %. At the severe level both methods flagged
almost every window, the z-score even slightly more, because the unbalance was then large enough to raise the overall
vibration level. On the healthy file both methods stayed close to zero. The z-score flagged more of the slight-unbalance
windows (11.7 % against 1.1 %), but at these low rates neither method would have raised an action.

## 9.3 Did the speed states prevent false alarms?

Within the healthy file the vibration level of sensor 1 was about five times higher at high speed than at low speed
(section 3.5), yet only 0.2 % of the healthy windows were flagged by the state-wise z-score and none by the FFT. The
states also mattered for detecting faults. When the same RMS z-score was computed against one global healthy average
instead of the speed states, the wide healthy spread across all speeds hid the faults: it flagged only 0.1 % of the 2E
windows and 12.2 % of the 3E windows, against 18.9 % and 38.4 % with the speed states. Comparing each window only with
healthy windows at the same speed therefore kept false alarms low and made faults visible.

## 9.4 Quality of the agent explanations

All five agents in all five final runs produced live crewAI explanations. They described the chosen methods, rates and
decisions correctly in most cases, but some sentences written by the small (1B-parameter) model contradicted the
structured facts: in Archit's live 3E run the strategy text spoke of the z-score although the FFT had been selected, and
the health text read a score of 1.00 as "no unbalance". Because every log kept the computed facts in a separate JSON block and the decisions were taken
from those facts, these errors did not affect any decision; the facts were treated as the authority (`docs/validation.md`).

## 9.5 Troubleshooting Note: the batch stopped after 2E

The college batch (`python main.py batch`) produced good runs for 0E, 1E and 2E and then stopped. In addition, four
attempts (`runs/2026-12-09_09-14-48` and `09-24-57` before the 0E run, `22-18-44` and `22-21-35` between the 2E and
3E runs) stopped after agent 1 or 2 without a decision. In manual mode the code waited for the Enter key after asking
for KNIME to be executed, and in these attempts Enter was pressed before KNIME had written its outputs, so Python found
no fresh `window_results.csv` and stopped (the cause is explained in section 10.4). To finish the evidence, 3E and 4E
were run individually with exactly the same settings, and the five good runs were combined in
`results/final_runs/final_results.md` and `batch_results.md`. The incomplete attempts were kept out of the results.

# 10. Automation with n8n

## 10.1 The n8n workflow

The workflow was automated in n8n with eight nodes (`n8n/sensor_workflow.json`):

| # | Node | Role |
|---|---|---|
| 1 | Manual Trigger | started a run on request |
| 2 | Schedule Trigger | started a run every hour when the workflow was active |
| 3 | HTTP Request | POST to `api.py` at `/run`, which ran the five agents and the KNIME analysis |
| 4 | If "Is it CRITICAL?" | tested `action.level` |
| 5 | Send Email | sent the alert "URGENT: shaft unbalance" with the file, score, severity and run folder |
| 6 | If "Is it WATCH?" | tested `action.level` on the remaining results |
| 7 | Edit Fields "WATCH notice" | recorded the notice |
| 8 | Edit Fields "NORMAL log" | recorded the normal result and the operating state |

One n8n execution therefore ran the complete chain, the agents, the KNIME analysis and the action, and exactly one of
the three branches was taken. During development the workflow was first tested on a laptop with a Python stand-in for
KNIME; such runs were labelled SIMULATED in every log and were never used as results.

## 10.2 Real demonstration on a laptop (Sana, 10 December 2026)

The demonstration used real KNIME on Windows with `KNIME_MODE=manual`: n8n called `api.py`, the agents prepared
`control.csv`, workflow 02 was executed in the KNIME window, and the decision returned to n8n. The request body was
`{"input_file": "3E.csv", "reuse_features": true, "offline": true}`, so the agents' texts used templates instead of the
language model, while all numbers came from KNIME. The run (`runs/2026-12-10_12-16-52`) recorded the engine "KNIME
(run manually in the KNIME window)", a heuristic unbalance score of 1.0, severity high, true level 3 and the action
CRITICAL, and the alert e-mail was received.

![n8n canvas after the real laptop run on 3E: the CRITICAL branch was taken and the e-mail node succeeded (recipient address hidden).](results/screenshots/n8n_laptop_real/01_n8n_canvas_critical_run_email_sent.png){width=100%}

![The decision returned to n8n by api.py: action level CRITICAL with its maintenance steps, decision source and the engine "KNIME (run manually in the KNIME window)".](results/screenshots/n8n_laptop_real/02_http_request_result_level_and_engine.png){width=100%}

![The same reply, scrolled: run folder 2026-12-10_12-16-52, severity high and true unbalance level 3.](results/screenshots/n8n_laptop_real/03_http_request_result_severity_and_run_folder.png){width=100%}

![The alert e-mail "URGENT: shaft unbalance" received on a phone: 3E.csv, severity high, with the run folder. The e-mail template still labels the value "P"; it was the heuristic unbalance score (1.0).](results/screenshots/n8n_laptop_real/05_critical_alert_email_received.jpeg){width=35%}

## 10.3 Troubleshooting Note: KNIME paths between Windows and Linux

The project ran in Ubuntu (WSL) on the laptop, while KNIME ran on Windows, and the imported workflow 02 still pointed all
six file nodes (three CSV Readers, the Model Reader and two CSV Writers) at the folder of the computer it was built on
(`/Users/.../Senso Agentic Workflow/`), which did not exist on the laptop. The Linux folder was translated into a
Windows path with `wslpath -w`, which gave `\\wsl.localhost\Ubuntu\home\...\sensor-agentic-workflow\knime_io`, and every
file node was pointed at that folder with "Local File System" and full paths, with both writers set to overwrite. A
test execution in KNIME then wrote fresh `states.csv` and `window_results.csv` (838 windows) into the Linux folder.

## 10.4 Troubleshooting Note: KNIME's manual mode ended its wait too early

In manual mode the original code printed "click Execute all in KNIME, then press Enter" and waited for the Enter key.
On the college computer four earlier attempts stopped after agent 1 or 2, and on the laptop the first n8n run failed
after two seconds with "KNIME workflow '02_analysis_engine' did not recreate nonempty window_results.csv, states.csv".
The cause was found by systematic debugging: a key press made before the prompt appeared (for example the Enter of a
pasted command) was stored by the terminal and consumed immediately by the wait, before KNIME had run. This was
reproduced in a test terminal, where the wait ended after 0.00 seconds. The wait for Enter was therefore removed:
Python deleted KNIME's old output files, printed the instruction, and continued by itself as soon as KNIME has
written new, complete files (same size at two checks in a row), with a 30-minute limit, from then on. Two tests were written first
and failed before the fix (`tests/test_knime_lifecycle.py`); after the fix the real laptop run in section 10.2
succeeded at the first attempt.

## 10.5 Demonstration on the college computer (Divisha, 10 December 2026)

The same workflow was imported into the older n8n version on the college computer, where the two If nodes were
recreated with identical conditions and the schedule trigger was removed. The run on real 3E data (started 16:48,
decision returned 16:55, run folder `results/final_runs/n8n_3E_2026-12-10_16-48-36`) used KNIME in manual mode, live
crewAI explanations with llama3.2 and the Jev rule fallback, and reached the CRITICAL branch.

![College-computer n8n run on 3E: the CRITICAL branch was taken; the e-mail node failed (section 10.6).](results/screenshots/n8n_college/01_workflow.png){width=100%}

![The decision returned to n8n on the college computer: level CRITICAL, rule fallback with the KNIME Random Forest severity, and the maintenance ticket file.](results/screenshots/n8n_college/02_http_result.png){width=100%}

## 10.6 Troubleshooting Note: the alert e-mail on the college computer

On the college computer the e-mail node timed out. Outbound connections from Docker and WSL were blocked there, most
likely by the firewall: both web and mail ports timed out from inside WSL, while Windows itself could connect. The node
was kept with a dummy credential to show the prepared e-mail and the error, and the delivered alert was demonstrated on
the laptop instead (section 10.2). On the laptop, signing in to Gmail from n8n with a Google account did not work, so
the Send Email node was used with Gmail's SMTP server and an app password.

![The prepared alert on the college computer: subject "URGENT: shaft unbalance", the CRITICAL steps and the ticket file as input, and the connection error as output.](results/screenshots/n8n_college/03_prepared_email.png){width=100%}

# 11. Use of Superpowers

The professor required the Superpowers skills (reference 9) to be used while building the system. Every member followed
the same sequence: **brainstorming** produced a design document, **writing-plans** produced a step-by-step plan,
the plan was carried out with **executing-plans**, every Python change was written test-first with
**test-driven-development**, errors were investigated with **systematic-debugging**, claims were checked with
**verification-before-completion**, and the work was reviewed with **requesting-code-review**. The evidence was
committed to each member's branch (Archit used the same skills through Codex, as his screenshot shows):

**Divisha** (features and severity model):

- Design (brainstorming): `docs/superpowers/specs/2026-12-07-divisha-features-model-design.md`
- Plan (writing-plans): `docs/superpowers/plans/2026-12-07-divisha-features-model.md`
- Tests (test-driven-development): `tests/test_fft_features.py`, 11 tests; eight deliberate faults were all detected
- Review (requesting-code-review): `docs/superpowers/reviews/2026-12-07-divisha-features-model-review.md`

**Archit** (strategy, speed states, agents and Jev):

- Design: `docs/superpowers/specs/2026-12-07-sensor-workflow-integration-design.md`
- Plan: `docs/superpowers/plans/2026-12-07-sensor-workflow-integration.md`
- Tests: `tests/test_strategy.py`, `tests/test_knime_runner.py`, `tests/test_jev_client.py`, `tests/test_jev_validation.py` and others
- Review: `docs/superpowers/reviews/2026-12-07-sensor-workflow-integration-review.md`; screenshots in `docs/superpowers/screenshots/`

**Sana** (Action Officer, n8n automation and report):

- Designs: `docs/superpowers/specs/2026-12-08-sana-actions-automation-design.md` and `docs/superpowers/specs/2026-12-10-final-report-design.md`
- Plans: `docs/superpowers/plans/2026-12-08-sana-actions-automation.md` and `docs/superpowers/plans/2026-12-10-final-report.md`
- Tests: `tests/test_actions.py`, `tests/test_cross_check.py`, `tests/test_make_results.py`, `tests/test_report_tools.py`, and the manual-mode tests in `tests/test_knime_lifecycle.py`
- Review: `docs/superpowers/reviews/2026-12-08-sana-actions-automation-review.md`

Systematic debugging was used, for example, to find the
cause of the manual-mode failure in section 10.4, and test-driven development for its fix. At the time of submission the
project had 144 automated tests, all passing.

![Sana's session: after brainstorming, the design was written to docs/superpowers/specs/ and committed, and the writing-plans skill was loaded to write the plan.](docs/superpowers/screenshots/sana_01_brainstorming_design_and_writing_plans.png){width=60%}

![Archit's session: the executing-plans and test-driven-development skills were used; the regression tests failed against the original code and passed after the changes.](report/figures/archit_superpowers_tdd.png){width=100%}

# 12. Discussion and Limitations

**Was the FFT better than the z-score?** For moderate and high unbalance, yes, clearly (section 9.2). This agreed with
the physics: an unbalance acts once per revolution and raises the peak at the rotation frequency, whereas the overall
vibration level is dominated by the speed. At the severe level the overall level also rose, and both methods detected
it. The choice between the methods was therefore a real one, and the agent made it from evidence in the healthy data.

**Which level was hardest?** The slight unbalance (level 1): its 1x amplitude was almost identical to that of the
healthy shaft, and the workflow, correctly given the evidence, decided NORMAL for it. The original authors of the
dataset reported the same difficulty. For the Random Forest, level 2 was hardest (recall 0.919).

**Limitations.**

- The data came from one laboratory rig with a single fault type; results on real plants may differ.
- The thresholds (z = 3; score 0.30 and 0.70) were design choices; on a real plant they would be tuned with the real
  costs of inspections and breakdowns.
- Held-out test blocks came from the same recordings as the training data, so the model accuracy may be slightly
  optimistic.
- Jev was not available on the college computer; the five final runs used the labelled rule fallback, and Jev was
  verified live only on 3E (same CRITICAL decision), with its operating-state answer differing from the most frequent
  state.
- Explanations written by the local language model sometimes contradicted the computed facts; the decisions did not
  depend on them.
- KNIME ran in manual mode (one click per run) in both demonstrations; KNIME's batch mode was implemented but not used
  for the final evidence.

**Future work** could use an order-tracking FFT for fast speed changes, add further fault types (for example
misalignment at 2x the rotation frequency), stream data live from a sensor, and send alerts to further channels.

# 13. Summary of Commands Used

The project was set up and checked with:

```
python -m venv .venv
source .venv/bin/activate          (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
python main.py check
python -m pytest
```

The severity model was trained in KNIME, the shared features and model were published, and the five final runs were
made with:

```
python main.py train-model
python main.py share
python main.py batch --reuse-features --knime-mode manual
python main.py run --input data/raw/3E.csv --reuse-features --knime-mode manual
```

The results table, the charts and the cross-check were produced with:

```
python -m tools.make_results
python -m tools.cross_check
```

For the n8n automation, the API was started and KNIME's folder was translated for Windows with:

```
python api.py
wslpath -w ~/sensor-agentic-workflow/knime_io
curl -X POST http://localhost:5000/run -H "Content-Type: application/json" \
     -d '{"input_file": "3E.csv", "reuse_features": true, "offline": true}'
```

The report itself was built with:

```
bash report/build_report.sh
```

# 14. Conclusion

An agentic workflow was built in which crewAI agents examined vibration data, chose an analysis method per sensor,
steered KNIME through a control file, decided on the shaft's condition and acted on that decision through maintenance
tickets, an action log and n8n alerts. Speed states separated a faster-running healthy machine from a faulty one, the
FFT of the once-per-turn component proved more sensitive than the overall vibration level to moderate and high
unbalance, KNIME's features were confirmed by an independent cross-check, and the Random Forest severity model reached
a test accuracy of 0.976. On the five real files the workflow decided NORMAL, NORMAL, WATCH, CRITICAL and CRITICAL,
matching the five unbalance levels, and a live Jev check on 3E reached the same CRITICAL decision as the rules. The
whole chain ran from one click in n8n, both on a laptop, where the alert e-mail was delivered, and on the college
computer. Each problem met on the way was diagnosed and fixed with tests, and every step was recorded in time-stamped
agent logs and in the Superpowers specifications, plans and reviews.

# References

1. Mey, O., Neudeck, W., Schneider, A., Enge-Rosenblatt, O. (2020). Machine Learning-Based Unbalance Detection of a
   Rotating Shaft Using Vibration Data. IEEE ETFA. arXiv:2005.12742.
2. Fraunhofer IIS/EAS. Vibration Measurements on a Rotating Shaft at Different Unbalance Strengths. Fordatis,
   https://fordatis.fraunhofer.de/handle/fordatis/151 (CC BY 4.0).
3. Vibration Analysis on Rotating Shaft, Kaggle mirror of reference 2,
   https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft
4. KNIME Analytics Platform documentation, https://docs.knime.com
5. crewAI documentation, https://docs.crewai.com
6. n8n documentation, https://docs.n8n.io
7. TypeSafe AI, Jev decision models, and Ollama decision-model support (2026).
8. NumPy FFT documentation, https://numpy.org/doc/stable/reference/routines.fft.html
9. Vincent, J. Superpowers: skills for AI coding agents, https://github.com/obra/superpowers

# Appendix A – FFT Code Explained Line by Line

The FFT ran inside KNIME, in the Python Script node of workflow `01_feature_engine` (component "Window Features"),
because KNIME's core node set has no FFT node. The code is `knime/scripts/fft_features.py`.

## A.1 The idea before the code

A vibration sensor gives a list of numbers over time (the time domain). The Fourier transform rewrites the same signal
as a sum of sine waves and shows how much of each frequency it contains (the frequency domain); the Fast Fourier
Transform (FFT) is a fast algorithm for this. An unbalanced shaft is pushed outward once per revolution: at 1500 RPM
the shaft turns 25 times per second, so the unbalance shakes the machine at 25 Hz, which appears in the spectrum as the
1x peak. A heavier unbalance gives a taller 1x peak, while random noise spreads its energy over all frequencies. A
z-score on the RMS measures the total loudness, in which a small rise at exactly 25 Hz hardly shows; the FFT looks at
the 25 Hz bin alone.

| Quantity | Formula | Value |
|---|---|---|
| samples per window, n | 2 s x 4096 | 8192 |
| frequency resolution | fs / n | 0.5 Hz |
| highest frequency visible (Nyquist) | fs / 2 | 2048 Hz |
| number of frequency bins | n / 2 + 1 | 4097 |
| rotation frequency range | 1060/60 to 1900/60 | about 17.7 to 31.7 Hz |

## A.2 Imports and settings

```
import knime.scripting.io as knio
import numpy as np
import pandas as pd

FS = float(knio.flow_variables.get("sampling_rate", 4096))
N = int(knio.flow_variables.get("window_samples", 8192))
THREADS = ["Vibration_1", "Vibration_2", "Vibration_3"]
```

| Line | Explanation |
|---|---|
| `import knime.scripting.io as knio` | KNIME's bridge to the node's input tables, output tables and flow variables. Outside KNIME (for example in the tests) this import fails, `knio` becomes `None`, and only the functions are loaded, so they can be tested. |
| `import numpy as np` | NumPy: fast maths on arrays, including `np.fft` and `np.hanning`. |
| `import pandas as pd` | pandas: KNIME tables are converted to pandas and back. |
| `FS = ...` | sampling rate, from a flow variable if present, otherwise 4096. |
| `N = ...` | samples per window: 2 s x 4096 = 8192. |
| `THREADS = ...` | the three sensor columns to analyse. |

## A.3 amplitude_spectrum(signal, fs)

```
x = np.asarray(signal, dtype=float)          # 1
n = len(x)                                   # 2
x = x - x.mean()                             # 3
w = np.hanning(n)                            # 4
spectrum = np.fft.rfft(x * w)                # 5
freqs = np.fft.rfftfreq(n, d=1.0 / fs)       # 6
amps = 2.0 * np.abs(spectrum) / w.sum()      # 7
amps[0] = amps[0] / 2.0                      # 8
return freqs, amps
```

| Line | Explanation |
|---|---|
| 1 | Converts the input (a column slice or a list) into a NumPy array of decimal numbers, which the FFT needs. |
| 2 | Number of samples in the window: 8192 for 2 seconds. |
| 3 | Removes the average value (the DC offset). A constant reading would otherwise appear as a large spike at 0 Hz and leak into nearby bins. |
| 4 | Creates the Hann window: 8192 weights shaped like a smooth hill, 0 at both ends and 1 in the middle. The FFT assumes the window repeats forever; a 2-second cut rarely ends where it started, and the jump at the joins would spread energy into neighbouring frequencies (spectral leakage). Fading the edges removes the jump. |
| 5 | Multiplies the signal by the window and runs the FFT for real-valued signals (`rfft`), which returns only the non-negative frequencies: 4097 complex numbers holding the size and the timing (phase) of each frequency. |
| 6 | Builds the matching frequency axis, 0, 0.5, ..., 2048 Hz, so `freqs[k]` is the frequency of `spectrum[k]`. |
| 7 | Turns the complex numbers into amplitudes in the sensor's unit: `np.abs` keeps the size; dividing by the sum of the Hann weights undoes the FFT's scaling and the window's reduction of the signal; the factor 2 restores the half of a real sine's energy that sits at the negative frequency. A sine of amplitude A then appears as a peak of height A (tested: 0.5 at 25 Hz and 0.2 at 50 Hz were recovered exactly). |
| 8 | The 0 Hz bin has no negative twin, so its doubling is undone. |

## A.4 amplitude_at(freqs, amps, target_hz, tolerance_hz=1.0)

```
band = (freqs >= target_hz - tolerance_hz) & (freqs <= target_hz + tolerance_hz)
return float(amps[band].max()) if band.any() else 0.0
```

| Line | Explanation |
|---|---|
| `band = ...` | A True/False mask selecting the bins within ±1 Hz of the target (five bins, 0.5 Hz apart). |
| `return ...` | The tallest amplitude inside the band is the 1x amplitude. A band is used because the speed varies slightly within 2 seconds, so the true frequency may fall between bins. |

## A.5 periodicity(freqs, amps, f_rot)

```
energy = amps ** 2
total = energy[1:].sum()
for h in harmonics:          # 1, 2, 3
    band = (freqs >= h * f_rot - tolerance_hz) & (freqs <= h * f_rot + tolerance_hz)
    at_rotation += energy[band].sum()
return float(at_rotation / total)
```

| Line | Explanation |
|---|---|
| `energy = amps ** 2` | Energy is proportional to the amplitude squared. |
| `total = ...` | Total energy, skipping the 0 Hz bin. |
| loop over `harmonics` | Adds up the energy near 1x, 2x and 3x the rotation frequency, where rotating faults appear. |
| `return ...` | A share between 0 and 1: near 1 means a rhythmic, once-per-turn signal, near 0 a noise-like one. This is one of the two pieces of evidence the Strategy Advisor used. |

## A.6 The main part: one pass per window

```
df = knio.input_tables[0].to_pandas()
rows = []
for window_id, w in df.groupby("window_id"):
    if len(w) < N:
        continue
    f_rot = w["Measured_RPM"].mean() / 60.0
    row = {"window_id": int(window_id)}
    for t in THREADS:
        freqs, amps = amplitude_spectrum(w[t].to_numpy(), FS)
        row[f"{t}_amp_1x"] = amplitude_at(freqs, amps, f_rot)
        row[f"{t}_amp_2x"] = amplitude_at(freqs, amps, 2 * f_rot)
        row[f"{t}_periodicity"] = periodicity(freqs, amps, f_rot)
    rows.append(row)
out = pd.DataFrame(rows)
out["window_id"] = out["window_id"].astype("int32")
knio.output_tables[0] = knio.Table.from_pandas(out)
```

| Line | Explanation |
|---|---|
| `df = ...to_pandas()` | Takes the KNIME table arriving at the node (all readings, tagged with `window_id`) as a pandas table. |
| `for window_id, w in ...` | Loops over the 2-second windows; `w` holds the 8192 readings of one window. |
| `if len(w) < N: continue` | Skips the incomplete last window. |
| `f_rot = ... / 60.0` | Mean RPM divided by 60 = rotation frequency in Hz, so the code always looks at the right frequency although the speed changes. |
| `for t in THREADS` | Repeats the analysis for each sensor thread. |
| `_amp_1x` | Height of the once-per-turn peak: the unbalance indicator. |
| `_amp_2x` | Twice-per-turn peak (misalignment or looseness would raise it); a model feature. |
| `_periodicity` | How rhythmic the window is; evidence for the strategy decision. |
| `out = pd.DataFrame(rows)` | One row per window. |
| `astype("int32")` | Makes `window_id` a KNIME integer, so the Joiner can match it with the GroupBy branch. |
| `knio.output_tables[0] = ...` | Hands the table back to KNIME as the node's output. |

## A.7 How the FFT result became a decision

1. In workflow 01, the Joiner combined these FFT features with the speed and RMS of each window.
2. In workflow 02, Math Formula nodes computed z = (amp_1x - healthy mean) / healthy standard deviation, using healthy
   windows of the same speed state.
3. The Rule Engine flagged a window when z > 3, if the Strategy Advisor had chosen the FFT for that thread.
4. The share of flagged windows went to the Decision Maker, which produced the unbalance score and the severity.
