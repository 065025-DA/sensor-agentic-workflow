# Design: Action Officer, n8n automation and final report (Sana)

Date: 2026-12-08 · Branch: `sana-actions-automation` · Status: approved by Sana

## Intent and why
The brief asks that the workflow "takes decisions for suitable actions and acts". Sana's part is the end of
the chain: turn the Jev probability P(unbalanced) and the severity into NORMAL / WATCH / CRITICAL, act on it
(ticket, log, e-mail through n8n), automate the whole run with n8n, analyse the results and compile the
report. Deadline is today, so the team guide (Part 6) is followed as written.

## Goals
1. `src/actions.py` covered by tests (`tests/test_actions.py`), commented in plain words; `docs/action_rules.md`.
2. n8n workflow (8 nodes, docs/07 §7.3) built by Sana in the n8n window, tested on 0E (NORMAL) and 4E
   (CRITICAL + Gmail), exported to `n8n/sensor_workflow.json`, screenshots in `results/screenshots/n8n/`.
3. Cross-check (`docs/cross_check.md`), results table (`results/results_table.xlsx`) and two charts.
4. Final report `report/Sensor_Agentic_Workflow_Report.docx` and `.pdf` from docs/11.

## Non-goals / anti-goals
- No change to the thresholds (0.30 / 0.70), file names or n8n node list: other members depend on them.
- Simulated numbers must never appear as results. Light-mode runs are labelled SIMULATED.

## Constraints (decided by Sana)
- **Light mode** on the laptop: `KNIME_MODE=simulate`, `"offline": true`, `"reuse_features": true`.
  n8n screenshots come from these runs and are labelled as automation evidence only.
- **Final runs are not yet on GitHub.** The report, table and charts leave clearly marked gaps:
  `[PENDING: <what> — from <who>]`.

## Approaches
Only one sensible approach: follow the team guide. Rejected: new thresholds or extra action levels
(breaks docs/02 and the viva answers); generating the n8n JSON by code (the guide requires it to be built
from scratch by Sana); waiting for the final runs before writing the report (deadline).

## Design
- **Tests first** (TDD): P=0.1 → NORMAL; P=0.5 → WATCH; P=0.9, severity 4 → CRITICAL; P=0.9, severity 1 →
  WATCH; boundaries P=0.30 → WATCH, P=0.70 with severity 3 → CRITICAL, P=0.29 → NORMAL; execute() writes a
  ticket for WATCH/CRITICAL only and appends one log line (log redirected to a temporary folder).
  Comparisons are `>=`, as in docs/02 §2.8.
- `actions.py` changes only if a test fails, plus plain-language comments.
- n8n: Sana builds it from click-by-click instructions; Claude guides and debugs.
- Report: built from docs/11 with everyone's existing sections; gaps marked PENDING.

## Left to the builder
Wording of ticket steps and of docs/action_rules.md; chart styling; report layout.
