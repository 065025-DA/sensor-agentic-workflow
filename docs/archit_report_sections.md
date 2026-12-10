# Archit's report sections

## Architecture
KNIME computes window features (01), state-conditioned z-scores and flags (02), and trains a Random Forest severity classifier (03). The Python pipeline's five agents inspect, choose a strategy, interpret results, decide severity and trigger action. Jev is intended to supply typed decisions; crewAI explains them. The Strategy Advisor writes methods and threshold into control.csv; Table Row to Variable supplies these to the Rule Engines. n8n routes the action, while five timestamped Markdown logs preserve the decisions. Live Jev/n8n execution needs separate verification.

## Strategy
The 836 healthy baseline windows yielded median periodicities of 0.016, 0.002 and 0.109 and RPM–RMS correlations of 0.983, 0.968 and 0.924. All pass the absolute correlation threshold of 0.50, but none passes periodicity 0.20. The documented fallback recommends FFT for all. A held-out comparison supports FFT especially for high unbalance, although RMS is stronger in some cases. See strategy_justification.md.

## Speed states and z-scores
The executed k-means node uses only rpm_mean, with three clusters at approximately 1188.58, 1473.10 and 1777.67 RPM. Each input window is compared with healthy mean and standard deviation in the same speed state. Both RMS and FFT 1x amplitudes use z = (value - state mean) / state standard deviation; upward deviations above 3 are flagged. The 3E run produced 837 windows; all matched their nearest centre. Changing only Sensor 1 from FFT to RMS changed 529 flags (607 to 184), with other columns unchanged. This proves the control mechanism rather than live model inference.

## Agents and Jev models
The existing code requests typed choice, noul and score answers; on an unavailable endpoint it uses labelled rule-based fallbacks. Offline templates explain evidence when text models are unavailable. Actual model availability and decision sources must be established from final logs.

## Final group-run update and strategy interpretation (9 Dec 2026)

Shaft unbalance typically produces vibration at the shaft's once-per-revolution (1x) rotational frequency. FFT isolates the amplitude near that frequency; overall RMS includes energy at other frequencies and changes with RPM. Comparing both features against healthy windows at the same speed helps separate operating-state changes from abnormal vibration. The fallback selected FFT for all three sensors because their healthy RPM–RMS correlations exceed 0.50, not because their median periodicities exceed 0.20. This does not imply FFT always outperforms RMS; the earlier control-switch experiment demonstrates the difference.

Divisha's five actual college runs used FFT for all sensors, live crewAI explanations, manual KNIME execution and a labelled rule fallback for Jev. The RF median matched all five true severity levels; actions were NORMAL, NORMAL, WATCH, CRITICAL and CRITICAL in level order. The college PC could not download a decision model. The subsequent live Tev1:0.8b 3E run selected FFT for all three sensors, matching the rules. The health decision fell back after an invalid response. The resulting heuristic 1.000, high severity and CRITICAL action matched the college run. All five crewAI explanations were generated live, but some prose contradicted the structured facts, which should be used as the authority. See `results/final_runs/final_results.md` and `docs/validation.md`.

## Viva demonstration

Data Inspector checks the shared KNIME feature tables and records provenance. Strategy Advisor asks Jev (or uses a labelled rule fallback), then writes the three selected methods and threshold to control.csv. KNIME reads this row through Table Row to Variable, assigns RPM clusters, calculates state-specific RMS and FFT z-scores, flags the chosen scores, and predicts severity with the Random Forest. Signal Analyst reports the actual windows and comparison rates. Decision Maker interprets typed choice, noul and score outputs, or uses the documented heuristic fallback and RF severity. The Action Officer and n8n handle maintenance routing. CrewAI produces the explanations; live decision provenance and explanation provenance are distinct. In the viva, show the actual control-switch outputs, 83-test report, five group run records and any subsequently verified live Jev evidence; do not claim a successful live decision until the run records support it.
