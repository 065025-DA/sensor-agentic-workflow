"""Tests for tools/cross_check.py: comparing KNIME's features with the Python reference."""

import pandas as pd

from tools.cross_check import compare_features


def test_compare_features_gives_absolute_and_percent_difference():
    knime = pd.DataFrame({"window_id": [0, 1], "Vibration_1_rms": [1.00, 2.00]})
    ref = pd.DataFrame({"window_id": [0, 1], "Vibration_1_rms": [1.01, 2.00]})

    out = compare_features(knime, ref, ["Vibration_1_rms"])

    row0 = out[(out.window_id == 0) & (out.feature == "Vibration_1_rms")].iloc[0]
    assert row0.knime == 1.00 and row0.python == 1.01
    assert abs(row0.abs_diff - 0.01) < 1e-12
    assert abs(row0.pct_diff - 0.01 / 1.01 * 100) < 1e-9     # % of the Python value
    assert len(out) == 2                                       # 2 windows x 1 feature


def test_compare_features_matches_rows_by_window_id_not_position():
    knime = pd.DataFrame({"window_id": [1, 0], "Vibration_1_rms": [2.0, 1.0]})
    ref = pd.DataFrame({"window_id": [0, 1], "Vibration_1_rms": [1.0, 2.0]})

    out = compare_features(knime, ref, ["Vibration_1_rms"])

    assert (out.abs_diff == 0).all()
