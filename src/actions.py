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
    """
    Return a dictionary describing what should be done:
        {"level": "NORMAL" | "WATCH" | "CRITICAL", "steps": [what the maintenance team should do]}

    p_unbalanced    : probability (0 to 1) that the shaft is unbalanced, from the Jev model
    severity_index  : 0 none, 1 slight, 2 moderate, 3 high, 4 severe
    operating_state : speed state (e.g. "high speed"), only used in the NORMAL message
    """
    # Severity counts as "high" from level 3 upwards (3 = "high", 4 = "severe").
    high = severity_index >= 3

    # The checks go from the most serious level down, so the first match wins.
    # ">=" means a value exactly on a line (0.30 or 0.70) moves UP a level:
    # when in doubt, the safer choice is to look at the machine.
    # CRITICAL needs BOTH: we are fairly sure (P >= 0.70) AND the unbalance is big.
    # Stopping a machine is expensive, so we do not stop it for a small unbalance.
    if p_unbalanced >= config.CRITICAL_PROBABILITY and high:
        level = "CRITICAL"
        steps = [
            "Stop the machine at the next safe opportunity.",
            "Inspect the shaft and the unbalance holder; re-balance the rotor.",
            "Check the roller bearing for damage caused by the unbalance.",
            "Re-run this workflow after the repair to confirm vibration is back to baseline.",
        ]
    # WATCH: an unbalance is possible (P >= 0.30), or likely but still small.
    # A false alarm here only costs an inspection, so we warn early.
    elif p_unbalanced >= config.WATCH_PROBABILITY:
        level = "WATCH"
        steps = [
            "Keep the machine running but increase monitoring frequency.",
            "Schedule a balancing check in the next planned maintenance window.",
            "Re-run this workflow within 24 hours to see whether vibration is rising.",
        ]
    # NORMAL: P below 0.30, nothing to fix. A fast-running machine is a different
    # speed STATE, not a fault, so the message names the state.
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
    action = dict(action)                            # copy, so the caller's dictionary is not changed

    # Act 1: a ticket only when someone must do something (WATCH or CRITICAL).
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

    # Act 2: every decision, NORMAL included, goes into the permanent action history,
    # so the team can see later what was decided and when.
    # (creates the file with a header the first time).
    # Act 3, the e-mail, is done by n8n with the dictionary returned below.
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
