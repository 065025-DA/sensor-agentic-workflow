# Archit's report sections

## Architecture
KNIME computes window features (01), state-conditioned z-scores and flags (02), and trains a Random Forest severity classifier (03). The Python pipeline's five agents inspect, choose a strategy, interpret results, decide severity and trigger action. Jev is intended to supply typed decisions; crewAI explains them. The Strategy Advisor writes methods and threshold into control.csv; Table Row to Variable supplies these to the Rule Engines. n8n routes the action, while five timestamped Markdown logs preserve the decisions. Live Jev/n8n execution needs separate verification.

## Strategy
The 836 healthy baseline windows yielded median periodicities of 0.016, 0.002 and 0.109 and RPM–RMS correlations of 0.983, 0.968 and 0.924. All pass the absolute correlation threshold of 0.50, but none passes periodicity 0.20. The documented fallback recommends FFT for all. A held-out comparison supports FFT especially for high unbalance, although RMS is stronger in some cases. See strategy_justification.md.

## Speed states and z-scores
The executed k-means node uses only rpm_mean, with three clusters at approximately 1188.58, 1473.10 and 1777.67 RPM. Each input window is compared with healthy mean and standard deviation in the same speed state. Both RMS and FFT 1x amplitudes use z = (value - state mean) / state standard deviation; upward deviations above 3 are flagged. The 3E run produced 837 windows; all matched their nearest centre. Changing only Sensor 1 from FFT to RMS changed 529 flags (607 to 184), with other columns unchanged. This proves the control mechanism rather than live model inference.

## Agents and Jev models
The existing code requests typed choice, noul and score answers; on an unavailable endpoint it uses labelled rule-based fallbacks. Offline templates explain evidence when text models are unavailable. Actual model availability and decision sources must be established from final logs.
