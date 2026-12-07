"""
report_writer.py
================
Purpose : Satisfy the brief's logging rule:
          "The output of every one of the agents will be saved in an md file
           within a folder having a date and time stamp."

Each run creates   runs/YYYY-MM-DD_HH-MM-SS/
and every agent writes one numbered Markdown file into it, e.g.

    01_data_inspector.md
    02_strategy_advisor.md
    03_signal_analyst.md
    04_decision_maker.md
    05_action_officer.md
    00_run_summary.md          (written last, links everything)

Every agent file has the same three parts so a reader can check the agent's
work at any stage:
    1. Facts computed by Python   (the numbers - reproducible)
    2. Decision                   (what was decided and BY WHOM: Jev model or rule)
    3. Agent's explanation        (the crewAI agent's narrative, or the offline template)
"""

import json
from datetime import datetime

import config


def create_run_dir():
    """Make a new time-stamped folder for this run and return its path."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    run_dir = config.RUNS_DIR / stamp
    n = 2
    while run_dir.exists():                     # two runs in the same second: add _2, _3 ...
        run_dir = config.RUNS_DIR / f"{stamp}_{n}"
        n += 1
    run_dir.mkdir(parents=True)
    return run_dir


def write_agent_file(run_dir, number, agent_name, role, facts, decision, explanation):
    """Write one agent's Markdown file and return its path."""
    file_name = f"{number:02d}_{agent_name.lower().replace(' ', '_')}.md"
    path = run_dir / file_name
    text = "\n".join([
        f"# {number:02d}. {agent_name}",
        "",
        f"*Role:* {role}  ",
        f"*Written:* {datetime.now():%Y-%m-%d %H:%M:%S}",
        "",
        "## 1. Facts computed by Python",
        "",
        "```json",
        json.dumps(facts, indent=2, default=str),
        "```",
        "",
        "## 2. Decision",
        "",
        decision,
        "",
        "## 3. Agent's explanation",
        "",
        explanation.strip(),
        "",
    ])
    path.write_text(text, encoding="utf-8")
    return path


def write_summary(run_dir, summary_lines):
    path = run_dir / "00_run_summary.md"
    path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    return path
