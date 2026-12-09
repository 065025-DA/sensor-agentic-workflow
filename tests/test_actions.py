"""
Tests for src/actions.py (the Action Officer, agent 5).

They check the two jobs of the Action Officer:
  1. choose_action(): turn P(unbalanced) and the severity into NORMAL / WATCH / CRITICAL,
  2. execute(): "act" by writing a maintenance ticket and a line in the action log.

The rules (docs/02_ARCHITECTURE.md section 2.8, team guide Part 6):
  NORMAL    P < 0.30
  WATCH     0.30 <= P < 0.70, or P >= 0.70 with severity below "high" (index < 3)
  CRITICAL  P >= 0.70 and severity "high" (3) or "severe" (4)
"""

import pytest

import config
from src import actions


@pytest.fixture
def log_file(tmp_path, monkeypatch):
    """Send the action log to a temporary folder, so tests never touch the real runs/ log."""
    path = tmp_path / "actions_log.csv"
    monkeypatch.setattr(config, "ACTIONS_LOG", path)
    return path


def make_context(p, severity_label="moderate"):
    """The facts the pipeline passes to execute() (same keys as src/pipeline.py)."""
    return {"file": "4E.csv", "operating_state": "high speed",
            "p_unbalanced": p, "severity_label": severity_label}


def level(p, severity_index):
    """Short helper: only the level chosen for a probability and a severity."""
    return actions.choose_action(p, severity_index, "high speed")["level"]


# ---------- 1. choosing the action ----------

def test_low_probability_is_normal():
    assert level(0.1, 0) == "NORMAL"


def test_middle_probability_is_watch():
    assert level(0.5, 2) == "WATCH"


def test_high_probability_high_severity_is_critical():
    assert level(0.9, 4) == "CRITICAL"


def test_high_probability_low_severity_is_watch():
    # sure there is unbalance, but it is still small: watch, do not stop the machine
    assert level(0.9, 1) == "WATCH"
    assert level(0.9, 2) == "WATCH"      # "moderate" is below "high"


def test_boundaries():
    assert level(0.29, 4) == "NORMAL"    # just below the WATCH line
    assert level(0.30, 0) == "WATCH"     # exactly on the WATCH line counts as WATCH
    assert level(0.70, 3) == "CRITICAL"  # exactly on the CRITICAL line with "high" severity
    assert level(0.69, 4) == "WATCH"     # just below the CRITICAL line


def test_every_action_has_steps():
    for p, sev in [(0.1, 0), (0.5, 2), (0.9, 4)]:
        assert actions.choose_action(p, sev, "low speed")["steps"], "each level must say what to do"


# ---------- 2. carrying out the action ----------

def test_execute_watch_writes_ticket_and_log(tmp_path, log_file):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    result = actions.execute(actions.choose_action(0.5, 2, "high speed"), run_dir, make_context(0.5))

    ticket = run_dir / "MAINTENANCE_TICKET_WATCH.md"
    assert ticket.exists()
    assert "0.50" in ticket.read_text(encoding="utf-8")
    assert result["ticket_file"] == ticket.name

    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2                      # header + one action
    assert lines[1].endswith("WATCH")


def test_execute_critical_writes_critical_ticket(tmp_path, log_file):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    result = actions.execute(actions.choose_action(0.9, 4, "high speed"), run_dir,
                             make_context(0.9, "severe"))
    assert (run_dir / "MAINTENANCE_TICKET_CRITICAL.md").exists()
    assert result["level"] == "CRITICAL"


def test_execute_normal_writes_no_ticket(tmp_path, log_file):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    result = actions.execute(actions.choose_action(0.1, 0, "low speed"), run_dir, make_context(0.1, "none"))

    assert list(run_dir.glob("MAINTENANCE_TICKET_*")) == []
    assert "ticket_file" not in result
    assert log_file.read_text(encoding="utf-8").strip().splitlines()[1].endswith("NORMAL")


def test_log_header_written_once(tmp_path, log_file):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    for p in (0.1, 0.5):
        actions.execute(actions.choose_action(p, 2, "high speed"), run_dir, make_context(p))

    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 3                      # one header, two actions
    assert lines[0].startswith("timestamp")
