## 6.6 Decision and action

The Decision Maker agent asked the Jev decision model two typed questions about the analysed data: whether the
shaft was unbalanced, which returned the probability P(unbalanced), and how severe the unbalance was, on the scale
0 none, 1 slight, 2 moderate, 3 high, 4 severe. When the Jev model could not be reached, documented rules were used
instead (P(unbalanced) = min(1, anomaly rate / 0.5); severity from the median Random Forest prediction), and the
agent's log recorded which source had decided.

The Action Officer agent (`src/actions.py`) converted these two values into one of three action levels:

| Level | Condition | Action carried out |
|---|---|---|
| NORMAL | P < 0.30 | one line in the action log `runs/actions_log.csv` |
| WATCH | 0.30 ≤ P < 0.70, or P ≥ 0.70 with severity below "high" | maintenance ticket: closer monitoring, a balancing check at the next planned maintenance, re-run within 24 hours; log line |
| CRITICAL | P ≥ 0.70 and severity "high" or "severe" | urgent ticket: stop the machine at the next safe moment, re-balance the shaft, inspect the bearing; log line; e-mail alert through n8n |

The thresholds reflected the unequal cost of the two possible errors. A false alarm cost one inspection, whereas a
missed fault let the once-per-turn wobble wear the bearings until the machine failed. A WATCH ticket was therefore
raised early, at a 30 % probability, because it did not stop the machine. Stopping the machine was itself costly, so
CRITICAL required both a high probability (at least 0.70) and a high or severe unbalance. A value exactly on a
threshold was assigned to the higher level, and the wide band between 0.30 and 0.70 ensured that an uncertain model
led to an inspection rather than a shutdown (`docs/action_rules.md`).

"Acting" consisted of three steps: a Markdown maintenance ticket was written into the run folder (WATCH and CRITICAL
only), a line was appended to the permanent action log for every run, and the decision was returned as JSON to n8n,
which sent the alert. The rules were verified by ten automated tests (`tests/test_actions.py`), covering each level,
the exact threshold values 0.30 and 0.70, the case of a high probability with only moderate severity, and the
ticket and log files. To show that the tests could detect errors, three deliberate faults were introduced one at a
time (strict instead of inclusive thresholds, "moderate" counted as high severity, a ticket written for NORMAL), and
each was detected by a test.

