# 05. Z-score, operating states and choosing the method

## 5.1 The z-score

```
z = (value - mean of healthy values) / standard deviation of healthy values
```

It says how many "typical wobbles" a value is away from normal. With roughly bell-shaped data, about 99.7% of healthy values fall between z = -3 and z = +3. So **z > 3 is flagged as unusual**.

Only the upper side is tested (`z > 3`), because unbalance adds vibration and never removes it.

In KNIME: the six **Math Formula** nodes of `02_analysis_engine` compute the z-scores, and the three **Rule Engine** nodes apply the threshold.

## 5.2 Two features, one statistic

The project scores two different features with the same z-score formula:

| Name in the code | Feature scored | Domain |
|---|---|---|
| z-score method (`z_rms_k`) | RMS = overall loudness of the window (KNIME GroupBy, standard deviation) | time |
| FFT method (`z_fft_k`) | `amp_1x` = height of the FFT peak at the rotation frequency (KNIME Python Script node) | frequency |

Because the statistic is identical, any difference in results comes only from the feature. That makes the comparison fair and easy to explain: *"the FFT method is the z-score of the 1x peak instead of the z-score of total loudness."*

## 5.3 Operating states: the professor's key point

> "an engine at rest may emit one kind of sensor data and this engine under load may emit another kind of sensor data and none of the two may be anomalous. They just point to different states of engine."

In this dataset the "states" are speeds. A healthy shaft at 1900 RPM vibrates much more than at 1100 RPM. The project handles this in three steps:

1. **Discover states.** KNIME's **k-Means** node runs on the RPM of the healthy baseline windows and finds three groups. Python names them `low_speed`, `medium_speed`, `high_speed` by their centre RPM. k-Means places three centre points on the RPM axis so that each window is as close as possible to its centre.
2. **Learn "normal" per state.** A **GroupBy** node (group = Cluster) gives the mean and standard deviation of every feature for each state.
3. **Judge each window against its own state.** The **Cluster Assigner** gives each input window its state and the **Joiner** attaches that state's statistics, so a fast window is compared only with healthy fast windows.

The proof: if the optional global z-score nodes are built (`docs/13`, end of section 13.3), every `03_signal_analyst.md` shows `anomaly_rate_global_z`, the result when states are ignored. Comparing it with the state-aware rates shows how much ignoring states distorts the result.

The Decision Maker also reports the operating state separately from the health verdict, so "running at high speed" and "unbalanced" are two different answers.

## 5.4 Choosing z-score or FFT (per thread)

Two measurements on KNIME's healthy baseline features, made by the Strategy Advisor (`src/strategy.py`):

| Evidence | Meaning | Points to |
|---|---|---|
| periodicity >= 0.20 | the thread is dominated by once-per-turn rhythm | FFT |
| abs(corr(RMS, RPM)) >= 0.50 | loudness changes with speed | FFT |
| neither | the thread is like noise around a stable level | z-score |

The Jev decision model receives this evidence as text and chooses `zscore` or `fft`, with probabilities. If Jev is not running, the rule above decides. The choice is written to `knime_io/control.csv`, and KNIME's Rule Engine nodes use it. `02_strategy_advisor.md` records which one decided.

## 5.5 Tuning (only if results look wrong on the real data)

Change one thing at a time and write down why. Python settings go in `.env`; KNIME settings in the named node:

| Symptom | Likely cause | Try |
|---|---|---|
| 0E (healthy) flagged as WATCH or CRITICAL | threshold too strict, or a speed state too wide | `Z_THRESHOLD=4` in `.env` (passed to KNIME via control.csv), or 5 clusters in the k-Means node |
| 1E not detected | small unbalance is genuinely hard (the dataset authors report this too) | report it honestly as a limitation; check the Random Forest severity |
| KNIME slow | large files | raise `-Xmx` in `knime.ini`; build and test on `data/sample` first |
