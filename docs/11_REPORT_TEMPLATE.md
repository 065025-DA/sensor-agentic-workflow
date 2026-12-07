# 11. Report template

Copy this structure into the group report (Word or Google Docs). Written in impersonal past tense, as required. Replace every `[ ]` with real numbers from the runs on the real dataset.

---

**Title:** An Agentic, KNIME-Driven Workflow for State-Aware Unbalance Detection in Rotating-Shaft Vibration Data

**Group members:** [name, roll number] x 3
**Course / Faculty / Date:** [ ]
**GitHub repository:** https://github.com/065025-DA-/sensor-agentic-workflow

---

## 1. Introduction

Rotating machines fail when shafts become unbalanced, and vibration monitoring is the standard way to detect this early. A single signal can, however, look different simply because a machine runs faster. The project developed an agentic workflow that examined multi-thread sensor data, selected an analysis strategy per thread (z-score or Fast Fourier Transform), separated operating states from genuine faults, and triggered maintenance actions automatically.

## 2. Objectives

[List the objectives from the brief; see docs/09_REQUIREMENTS_CHECKLIST.md]

## 3. Dataset

The "Vibration Measurements on a Rotating Shaft at Different Unbalance Strengths" dataset (Fraunhofer IIS/EAS; Kaggle mirror) was selected. [Use docs/03_DATASET.md: description, table of files, justification, alternatives rejected.]

## 4. Data understanding

The evaluation files were loaded and inspected. Speed ranged from [ ] to [ ] RPM. [Insert states.png and describe how speed changed.] The healthy baseline showed [ ]. [Insert spectrum_comparison.png and describe the 1x peak.]

## 5. System architecture

[Diagram from README / docs/02_ARCHITECTURE.md.] The workflow was organised into five crewAI agents and three KNIME workflows. KNIME served as the data-processing and model-development engine; a Jev-style decision model made typed decisions with probabilities; the agents examined KNIME's outputs, steered KNIME through a control file and produced explanations. n8n triggered the workflow through a Flask API, which ran KNIME in batch mode, and routed the outcome. [Insert screenshots of the three KNIME workflows.]

## 6. Methodology

### 6.1 Windowing and features
In KNIME, the first 40960 rows (10-second start-up) were removed with a Row Filter, and a Math Formula node assigned each row to a 2-second window (8192 samples). A GroupBy node computed the mean speed and, per thread, the standard deviation (equal to the RMS of the mean-removed signal). [ ]

### 6.2 Operating states
The KNIME k-Means node, applied to baseline window speeds, identified three states with centres at [ ], [ ] and [ ] RPM; a Cluster Assigner applied them to the input windows.

### 6.3 Strategy selection
Periodicity and speed dependence were measured per thread (table: thread, periodicity, correlation, method chosen, decided by). [From 02_strategy_advisor.md.]

### 6.4 Z-score and FFT analysis
[Formulas. The FFT was computed in KNIME's Python Script node: mean removal, Hann window, rfft, amplitude scaling, 1x peak (docs/04_FFT_EXPLAINED.md as an appendix). Z-scores were computed with Math Formula nodes against per-state statistics, and Rule Engine nodes applied the method selected by the Strategy Advisor through control.csv.]

### 6.5 Severity model
A Random Forest was trained in KNIME (Random Forest Learner) on [ ] windows and tested (Predictor, Scorer) on [ ] windows using a block-wise split. [From knime_io/severity_model_report.md and the Scorer view.]

### 6.6 Decision and action
[Jev questions; thresholds 0.30 / 0.70; action levels.]

## 7. Results

### 7.1 Method comparison
| File | z-score anomaly rate | FFT anomaly rate | global z (no states) |
|---|---|---|---|
| 0E | [ ] | [ ] | [ ] |
| ... | | | |

### 7.2 End-to-end decisions
[Paste runs/batch_results.md.]

### 7.3 Severity model
Test accuracy was [ ]. [Confusion matrix and top features.]

### 7.4 Automation
[n8n screenshots: canvas, CRITICAL execution, NORMAL execution.]

## 8. Discussion

[Was the FFT better than the z-score, and why? Did state awareness reduce false alarms on 0E? Which levels were hard? Agent explanation quality.]

## 9. Limitations and future work

[From docs/10_VIVA_PREP.md "Limitations".]

## 10. Conclusion

[ ]

## References

1. Mey, O., Neudeck, W., Schneider, A., Enge-Rosenblatt, O. (2020). Machine Learning-Based Unbalance Detection of a Rotating Shaft Using Vibration Data. IEEE ETFA. arXiv:2005.12742.
2. Fraunhofer IIS/EAS. Vibration Measurements on a Rotating Shaft at Different Unbalance Strengths. Fordatis, https://fordatis.fraunhofer.de/handle/fordatis/151 (CC BY 4.0).
3. KNIME Analytics Platform documentation, https://docs.knime.com
4. crewAI documentation, https://docs.crewai.com
5. n8n documentation, https://docs.n8n.io
6. TypeSafe AI, Jev, and Ollama decision-model support (2026).
7. NumPy FFT documentation, https://numpy.org/doc/stable/reference/routines.fft.html

## Appendices

A. Line-by-line FFT explanation (docs/04_FFT_EXPLAINED.md)
B. KNIME workflows, node by node (docs/13_KNIME_BUILD_GUIDE.md)
C. Module guide (docs/08_MODULE_GUIDE.md)
D. Sample agent logs from one run (01 to 05 .md files)
