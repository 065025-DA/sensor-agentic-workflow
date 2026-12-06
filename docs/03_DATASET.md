# 03. Dataset

## 3.1 Source

- **Name:** Vibration Measurements on a Rotating Shaft at Different Unbalance Strengths
- **Creators:** Oliver Mey, Willi Neudeck, André Schneider, Olaf Enge-Rosenblatt, Fraunhofer IIS/EAS, Dresden
- **Kaggle mirror (download used):** https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft
- **Original:** https://fordatis.fraunhofer.de/handle/fordatis/151 (licence CC BY 4.0)
- **Paper:** Mey et al., "Machine Learning-Based Unbalance Detection of a Rotating Shaft Using Vibration Data", IEEE ETFA 2020, https://arxiv.org/abs/2005.12742

## 3.2 What was measured

An electronically commutated DC motor drives a shaft through a roller bearing. A 3D-printed holder on the shaft carries small weights at different radii to create unbalance. Three vibration sensors record at **4096 samples per second**, and the motor speed is varied during each recording.

| File | Unbalance | Radius (mm) | Mass (g) | Role in this project |
|---|---|---|---|---|
| 0E | none | - | - | **healthy baseline** (defines "normal" per speed state) |
| 1E | slight | 14 | 3.281 | fault, level 1 |
| 2E | moderate | 18.5 | 3.281 | fault, level 2 |
| 3E | high | 23 | 3.281 | fault, level 3 |
| 4E | severe | 23 | 6.614 | fault, level 4 |

Evaluation files ("E") are about 28 minutes each, with speed between about 1060 and 1900 RPM. Development files ("D", about 107 minutes each) are not used, to keep memory needs low.

Columns: `V_in` (motor controller input voltage), `Measured_RPM`, `Vibration_1`, `Vibration_2`, `Vibration_3`.

## 3.3 Why this dataset fits every requirement

| Requirement in the brief | How the dataset meets it |
|---|---|
| "different threads or features of sensor data" | three vibration sensors = three threads, plus the RPM feature |
| "threads can denote different states of a device ... none of the two may be anomalous" | speed varies from about 1060 to 1900 RPM: low and high speed are both healthy states with different vibration |
| anomalies to detect | four unbalance strengths with known labels, so detection can be checked |
| "is z-score good enough or need FFT" | unbalance appears at the rotation frequency (1x). The overall vibration level also rises with speed, so a plain z-score is confused by speed, while the FFT isolates the 1x peak. The decision is real, not cosmetic. |
| FFT feasible | 4096 Hz sampling, so frequencies up to 2048 Hz can be seen; rotation is only 17 to 32 Hz, with no aliasing |
| data sources listed by the professor | downloaded from **Kaggle** |
| explainable in a viva | "a heavier weight makes a bigger once-per-turn wobble" needs no engineering background |

## 3.4 Alternatives considered and rejected

| Dataset | Reason rejected |
|---|---|
| CWRU bearing data (Case Western) | strong benchmark, but bearing fault frequencies need engineering background to explain; MATLAB `.mat` files |
| UCI Accelerometer (cooling fan) | easy, but sampled at only 50 Hz while the fan turns up to about 32 Hz, so the FFT aliases at high speeds |
| Real-world power-grid oscillograms (Scientific Data, 2026) | only 480 of about 50,000 files labelled; faults are short transients, better suited to wavelets than FFT |
| Kaggle pump sensor data | one reading per minute, so FFT is meaningless |

## 3.5 Known limitations (state these honestly in the report)

- Lab rig, not a factory machine; unbalance is the only fault type.
- Speed changes during each file, which is why windows and speed states are needed.
- The smallest unbalance (level 1) is hard to detect; the original authors also report lower accuracy for small unbalances.
