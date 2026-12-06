"""
actions.py
==========
Purpose : Turn the final decision into an ACTION and carry it out.
          (The brief: "takes decisions for suitable actions and acts".)

Three action levels, chosen from the probability that the shaft is
unbalanced (from the Jev decision model) and the severity score:

    NORMAL    p < 0.30                      -> log the state, nothing to fix
    WATCH     0.30 <= p < 0.70, or p >= 0.70 with severity below "high"
                                            -> open a maintenance ticket, re-check soon
    CRITICAL  p >= 0.70 and severity >= "high"
                                            -> open an urgent ticket, recommend stopping
                                               the machine and re-balancing the shaft

"Acting" here means:
    1. writing a maintenance ticket (Markdown) into the run folder,
    2. appending a line to runs/actions_log.csv (the history of all actions),
    3. returning the action as JSON so n8n can send an e-mail / Slack alert.
"""

import csv
from datetime import datetime

import config


def choose_action(p_unbalanced, severity_index, operating_state):
    """Return a dictionary describing what should be done."""
    high = severity_index >= 3                    # 3 = "high", 4 = "severe"
    if p_unbalanced >= config.CRITICAL_PROBABILITY and high:
        level = "CRITICAL"
        steps = [
            "Stop the machine at the next safe opportunity.",
            "Inspect the shaft and the unbalance holder; re-balance the rotor.",
            "Check the roller bearing for damage caused by the unbalance.",
            "Re-run this workflow after the repair to confirm vibration is back to baseline.",
        ]
    elif p_unbalanced >= config.WATCH_PROBABILITY:
        level = "WATCH"
        steps = [
            "Keep the machine running but increase monitoring frequency.",
            "Schedule a balancing check in the next planned maintenance window.",
            "Re-run this workflow within 24 hours to see whether vibration is rising.",
        ]
    else:
        level = "NORMAL"
        steps = [
            f"No fault found. Machine is operating normally in the {operating_state} state.",
            "Continue routine monitoring.",
        ]
    return {"level": level, "steps": steps}


def execute(action, run_dir, context):
    """
    Carry out the action. `context` holds file name, probabilities etc.
    Returns the action dictionary with the path of the ticket (if any).
    """
    action = dict(action)
    if action["level"] in ("WATCH", "CRITICAL"):
        ticket = run_dir / f"MAINTENANCE_TICKET_{action['level']}.md"
        lines = [
            f"# Maintenance ticket - {action['level']}",
            "",
            f"- Created: {datetime.now():%Y-%m-%d %H:%M:%S}",
            f"- Data file: {context['file']}",
            f"- Operating state: {context['operating_state']}",
            f"- Probability shaft is unbalanced: {context['p_unbalanced']:.2f}",
            f"- Severity: {context['severity_label']}",
            "",
            "## Required steps",
            "",
        ] + [f"{i}. {s}" for i, s in enumerate(action["steps"], 1)]
        ticket.write_text("\n".join(lines), encoding="utf-8")
        action["ticket_file"] = ticket.name          # file name inside the run folder

    # Append to the permanent action history (creates the file with a header the first time).
    config.ACTIONS_LOG.parent.mkdir(parents=True, exist_ok=True)
    new_file = not config.ACTIONS_LOG.exists()
    with open(config.ACTIONS_LOG, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["timestamp", "run_folder", "file", "operating_state",
                             "p_unbalanced", "severity", "action"])
        writer.writerow([f"{datetime.now():%Y-%m-%d %H:%M:%S}", run_dir.name, context["file"],
                         context["operating_state"], f"{context['p_unbalanced']:.2f}",
                         context["severity_label"], action["level"]])
    return action
