# Action rules: how a probability becomes an action

Owner: Sana · Code: `src/actions.py` · Tests: `tests/test_actions.py` · Settings: `config.py`
(`WATCH_PROBABILITY = 0.30`, `CRITICAL_PROBABILITY = 0.70`)

The Decision Maker (agent 4) asks the Jev decision model two questions and gets back:

- **P(unbalanced)**: how likely it is, from 0 to 1, that the shaft carries an unbalance;
- **severity**: how big the unbalance is, on the scale 0 none, 1 slight, 2 moderate, 3 high, 4 severe.

The Action Officer (agent 5) turns these two numbers into one of three actions, and then carries it out.

## The three levels

| Level | Condition | What it means for the maintenance team | What the system does |
|---|---|---|---|
| **NORMAL** | P < 0.30 | The machine is healthy. A higher vibration at high speed is a normal speed state, not a fault. | One line in `runs/actions_log.csv`; n8n "NORMAL log" branch. |
| **WATCH** | 0.30 ≤ P < 0.70, or P ≥ 0.70 with severity below "high" | An unbalance is possible, or likely but still small. The machine can keep running. | Maintenance ticket `MAINTENANCE_TICKET_WATCH.md`: monitor more often, plan a balancing check, re-run the workflow within 24 hours. Log line; n8n "WATCH notice". |
| **CRITICAL** | P ≥ 0.70 and severity "high" or "severe" | An unbalance is very likely and big enough to damage the bearings. | Urgent ticket `MAINTENANCE_TICKET_CRITICAL.md`: stop the machine at the next safe moment, re-balance the shaft, check the bearing, re-run after the repair. Log line; n8n e-mails an alert. |

A value exactly on a line moves **up** a level: P = 0.30 is WATCH, and P = 0.70 with high severity is CRITICAL.
When in doubt, the safer choice is to look at the machine.

## Why 0.30 and 0.70

The two possible mistakes do not cost the same:

- **A false alarm** (we warn, but the shaft is fine) costs one inspection: a technician's time.
- **A missed fault** (we say NORMAL, but the shaft is unbalanced) lets the wobble wear the bearings until
  the machine breaks: an expensive repair and lost production.

So the system warns **early**: already at a 30 % chance it opens a WATCH ticket. A WATCH costs little because
the machine keeps running.

Stopping the machine is itself expensive, so CRITICAL needs **two** things: the model is fairly sure
(P ≥ 0.70, at least 7 chances in 10) **and** the unbalance is big (severity high or severe). A likely but
slight unbalance stays at WATCH: it is watched and planned for, not an emergency.

The gap between 0.30 and 0.70 is deliberately wide. Probabilities near 0.5 mean "the model is unsure",
and an unsure answer should lead to a check, never to a stop.

## What "acts" means here

The brief asks that the workflow "decides on suitable actions and **acts**". The Action Officer acts in three ways:

1. **Ticket:** writes a Markdown maintenance ticket into the run folder (WATCH and CRITICAL only).
2. **Log:** appends one line to `runs/actions_log.csv` for every run, NORMAL included, so the history of
   decisions can be checked later.
3. **Alert:** returns the decision as JSON to n8n, which routes it: Gmail alert (CRITICAL), notice (WATCH)
   or log (NORMAL).

## Fallback

If the Jev model cannot be reached, P(unbalanced) comes from a rule instead (docs/02 §2.7:
`min(1, anomaly_rate / 0.5)`). The action rules above stay the same. The agent's .md file records which source
decided.
