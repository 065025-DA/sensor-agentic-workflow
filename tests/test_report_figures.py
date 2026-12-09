"""Tests for tools/make_report_figures.py: helpers that pick raw windows for the report figures."""

import pandas as pd

from tools.make_report_figures import matching_windows, window_start_row


def test_window_start_row_skips_start_up_and_steps_one_window():
    # 10 s start-up skipped at 4096 samples/s, then one 8192-sample window per window_id
    assert window_start_row(0) == 40960
    assert window_start_row(3) == 40960 + 3 * 8192


def test_matching_windows_picks_the_pair_with_the_same_speed():
    healthy = pd.DataFrame({"window_id": [0, 1, 2], "rpm_mean": [1180.0, 1775.0, 1470.0],
                            "state": ["low_speed", "high_speed", "medium_speed"]})
    faulty = pd.DataFrame({"window_id": [5, 6, 7], "rpm_mean": [1790.0, 1778.0, 1200.0],
                           "state": ["high_speed", "high_speed", "low_speed"]})
    # target 1777.7 rpm: closest high-speed window in each file
    assert matching_windows(healthy, faulty, "high_speed", 1777.7) == (1, 6)
