# 11. Report template

Copy this structure into the group report (Word or Google Docs). Written in impersonal past tense, as required. Replace every `[ ]` with real numbers from the runs on the real dataset.

---

**Title:** An Agentic Workflow for State-Aware Unbalance Detection in Rotating-Shaft Vibration Data

**Group members:** [name, roll number] x 3
**Course / Faculty / Date:** [ ]
**GitHub repository:** https://github.com/065008gif/sensor-agentic-workflow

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

[Diagram from README / docs/02_ARCHITECTURE.md.] The workflow was organised into five crewAI agents. Python modules computed all numbers, a Jev-style decision model made typed decisions with probabilities, and the agents produced explanations. n8n triggered the workflow through a Flask API and routed the outcome.

## 6. Methodology

### 6.1 Windowing and features
Signals were split into 2-second windows (8192 samples) after a 10-second start-up was discarded. [ ]

### 6.2 Operating states
KMeans clustering on baseline RPM identified three states with centres at [ ], [ ] and [ ] RPM.

### 6.3 Strategy selection
Periodicity and speed dependence were measured per thread (table: thread, periodicity, correlation, method chosen, decided by). [From 02_strategy_advisor.md.]

### 6.4 Z-score and FFT analysis
[Formulas; FFT pipeline: mean removal, Hann window, rfft, amplitude scaling, 1x peak. Refer to docs/04_FFT_EXPLAINED.md and include it as an appendix.]

### 6.5 Severity model
A Random Forest classifier was trained on [ ] windows and tested on [ ] windows using a block-wise split. [From models/severity_model_report.md.]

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
3. crewAI documentation, https://docs.crewai.com
4. n8n documentation, https://docs.n8n.io
5. TypeSafe AI, Jev, and Ollama decision-model support (2026).
6. SciPy FFT documentation, https://docs.scipy.org/doc/scipy/reference/fft.html

## Appendices

A. Line-by-line FFT explanation (docs/04_FFT_EXPLAINED.md)
B. Module guide (docs/08_MODULE_GUIDE.md)
C. Sample agent logs from one run (01 to 05 .md files)
