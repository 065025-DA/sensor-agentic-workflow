# 10. Viva preparation

Short answers each member should be able to give in their own words.

## The project

**Q: What does your system do, in one sentence?**
It watches three vibration sensors on a rotating shaft, works out whether the shaft is unbalanced even while the speed keeps changing, and raises a maintenance ticket or alert when it is.

**Q: Why is it "agentic" and not just a script?**
It examines the data and **chooses** its own analysis method per sensor thread (z-score or FFT) from evidence, then decides on health and on an action, and carries the action out. Each decision is made by a model (Jev) and explained by an agent, and every step leaves a log for review.

**Q: Why five agents?**
One per verb in the brief: examine (Inspector), decide strategy (Strategy Advisor), analyse (Signal Analyst), decide (Decision Maker), act (Action Officer).

**Q: What do the LLM agents do if Jev decides?**
They explain. Python computes the numbers, Jev picks the answer, and the crewAI agents turn facts and decisions into readable reasoning in the .md files. They are told never to invent numbers.

## Dataset

**Q: Why this dataset?**
It has three sensor threads, changing speed (normal states) and four labelled unbalance levels (anomalies). It is sampled at 4096 Hz, which is enough for a clean FFT, and it comes from Fraunhofer via Kaggle.

**Q: Why only the E files?**
Each is about 28 minutes; the D files are about 107 minutes and need too much memory for a laptop. Five E files already cover all five unbalance levels.

## States vs anomalies

**Q: How do you tell "a different state" from "a fault"?**
KMeans groups the healthy baseline windows into low, medium and high speed. Every new window is compared only with healthy windows of its own speed state. A fast healthy window is therefore normal, not anomalous.

**Q: Prove that states matter.**
`anomaly_rate_global_z` in `03_signal_analyst.md` shows the result when states are ignored. Comparing it with the state-aware rate shows the distortion.

## z-score vs FFT

**Q: What is a z-score?**
(value − healthy mean) / healthy standard deviation: how many standard deviations from normal. Above 3 is unusual.

**Q: When is z-score enough and when is FFT needed?**
z-score is enough when a fault simply makes a noisy signal louder. FFT is needed when the signal is periodic or its level depends on speed, because the fault hides inside the once-per-turn rhythm. The evidence is periodicity and the correlation between RMS and RPM.

**Q: What exactly does the FFT find here?**
The peak at the rotation frequency, RPM / 60 Hz (the "1x" peak). Unbalance pushes the shaft once per turn, so it raises that peak.

**Q: Why a Hann window?** To reduce spectral leakage from cutting the signal into 2-second pieces.
**Q: Why subtract the mean?** To remove the 0 Hz spike.
**Q: Why multiply by 2 and divide by the window sum?** To scale the result so that a sine of amplitude A shows as A (one-sided spectrum, window correction).
**Q: Frequency resolution?** fs / n = 4096 / 8192 = 0.5 Hz.
**Q: Could aliasing happen?** No. The Nyquist limit is 2048 Hz and rotation is at most about 32 Hz.

## Models

**Q: Why KMeans?** It needs no labels and finds natural speed groups; three states are easy to explain.
**Q: Why a Random Forest?** It works well on small numeric tables, needs no scaling, and its feature importances show which features matter (usually the 1x amplitudes).
**Q: Why the block train/test split?** Speed ramps within each file and neighbouring windows are near-copies. Block-wise holdout covers all speeds without leaking near-duplicates.

## Jev

**Q: What is a Jev model?** A decision model from TypeSafe AI (September 2026) that returns calibrated probabilities for typed questions instead of text.
**Q: Where do you use it?** Choosing z-score or FFT per thread, and the final operating state, P(unbalanced) and severity.
**Q: Why not ask the LLM?** Fixed answer sets and probabilities are exactly what the action thresholds need; an LLM returns free text with no calibrated confidence.
**Q: What if it is down?** Documented rule fallbacks decide, and the log says so.

## Automation and logging

**Q: What does n8n do?** It triggers the run (manual or hourly), calls the Python API, and routes the decision into a CRITICAL alert, WATCH notice or NORMAL log.
**Q: Where is every agent's output?** In `runs/<date_time>/01..05_*.md`, each with facts, decision and explanation.

## Limitations (say them before being asked)

- Lab rig with a single fault type (unbalance).
- The smallest unbalance is hard to separate from healthy data; the original authors report the same.
- Thresholds (z = 3, P = 0.3 / 0.7) are design choices and would be tuned with a real plant's maintenance costs.
- Local LLM explanations can be generic; the numbers and decisions do not depend on them.

**Q: How would you improve it?** Use an order-tracking FFT for fast speed changes, add more fault types (misalignment at 2x), stream data live from a sensor, and send real e-mail or Slack alerts from n8n.
