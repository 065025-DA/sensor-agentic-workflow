# 8. Discussion

**Was the FFT better than the z-score?** The independent comparison in section 7.1 indicated that the FFT
1x z-score flagged considerably more windows than the RMS z-score at moderate and high unbalance (for example
55.6 % against 0 % on sensor 1 at level 2, and 78.2 % against 27.0 % at level 3), while flagging few healthy windows
(at most 1.85 %). This agreed with the physics: an unbalance acts once per revolution and therefore raises the peak at
the rotation frequency, whereas the overall vibration level is dominated by the speed. At the severe level the RMS
z-score also flagged most windows (100 % on sensors 1 and 2, 68.9 % on sensor 3), because the unbalance was then large enough to raise the overall level.
[PENDING: confirm with the final-run anomaly rates in section 7.1 — Sana, after Divisha's final runs]

**Which level was hardest?** The slight unbalance (level 1) was hardest for the anomaly rates: its 1x amplitude was
almost identical to that of the healthy shaft (median 0.0016 against 0.0015 at 1,300–1,600 RPM), and neither method
flagged more than 13.7 % of its windows. For the Random Forest severity model, level 2 was hardest (recall 0.919),
mostly confused with level 1. The original authors of the dataset reported the same difficulty with the smallest
unbalance.

**Did speed states prevent false alarms on 0E?** Within the healthy file, the RMS of sensor 1 rose from a median of
0.0017 at 1,000–1,300 RPM to 0.0092 at 1,600–2,000 RPM. Compared with one global average, every high-speed window
would have appeared abnormal. Judged against healthy windows of the same speed state, at most 1.85 % of the healthy
held-out windows were flagged. [PENDING: final-run action for 0E (expected NORMAL) and the global z-score rate
without states from `03_signal_analyst.md` — Divisha / Archit]

**Agent explanations.** [PENDING: assessment of the crewAI explanations and the "decided by Jev" lines in the final
run logs (LLM and Jev ON) — Archit]

# 9. Use of Superpowers

The professor required the Superpowers skills to be used while building the system. Every member followed the same
sequence: brainstorming produced a design document, writing-plans produced a step-by-step plan, the Python code was
written test-first (test-driven development), errors were investigated with systematic debugging, work was checked
with verification-before-completion, and the branch was reviewed with requesting-code-review. The evidence was
committed to each member's branch:

| Member | Design (brainstorming) | Plan (writing-plans) | Tests (test-driven development) | Review |
|---|---|---|---|---|
| Divisha | `docs/superpowers/specs/2026-12-07-divisha-features-model-design.md` | `docs/superpowers/plans/2026-12-07-divisha-features-model.md` | `tests/test_fft_features.py` (11 tests, eight deliberate faults detected) | `docs/superpowers/reviews/2026-12-07-divisha-features-model-review.md` |
| Archit | `docs/superpowers/specs/2026-12-07-sensor-workflow-integration-design.md` | `docs/superpowers/plans/2026-12-07-sensor-workflow-integration.md` | `tests/test_strategy.py`, `test_knime_runner.py`, `test_jev_client.py` and others | `docs/superpowers/reviews/2026-12-07-sensor-workflow-integration-review.md`; screenshots in `docs/superpowers/screenshots/` |
| Sana | `docs/superpowers/specs/2026-12-08-sana-actions-automation-design.md` | `docs/superpowers/plans/2026-12-08-sana-actions-automation.md` | `tests/test_actions.py`, `test_cross_check.py`, `test_make_results.py` | `docs/superpowers/reviews/2026-12-08-sana-actions-automation-review.md` |

At the time of writing the whole project had 115 automated tests, all passing.

# 10. Limitations and future work

- The data came from one laboratory rig with a single fault type (unbalance); results on real plants may differ.
- The slight unbalance was hard to separate from the healthy shaft, as also reported by the dataset's authors.
- The thresholds (z = 3; P = 0.30 and 0.70) were design choices; on a real plant they would be tuned with the actual
  costs of inspections and breakdowns.
- Held-out test blocks came from the same recordings as the training data, so the model accuracy may be slightly
  optimistic.
- Explanations written by local language models can be generic; the numbers and decisions did not depend on them.
- The n8n alert was demonstrated in light mode on a laptop. [PENDING: result of the final demonstration with the full
  models — Sana]

Future work could use an order-tracking FFT for fast speed changes, add further fault types (for example misalignment
at 2x the rotation frequency), stream data live from a sensor, and send alerts to further channels such as Slack.

# 11. Conclusion

An agentic workflow was built in which crewAI agents examined vibration data, chose an analysis method per sensor,
steered KNIME through a control file, decided on the shaft's condition with a Jev decision model and acted on that
decision through maintenance tickets, an action log and n8n alerts. Speed states separated a faster-running healthy
machine from a faulty one, and the FFT of the once-per-turn component proved more sensitive to moderate and high
unbalance than the overall vibration level. KNIME's features were confirmed by an independent cross-check, and the
Random Forest severity model reached a test accuracy of 0.976.
[PENDING: one sentence on the final end-to-end decisions for 0E–4E — Sana, after the final runs]
