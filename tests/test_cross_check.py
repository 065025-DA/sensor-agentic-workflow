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


# ---------- missing input files must give a PENDING gap, not a crash ----------

import config
from tools import cross_check


def _point_paths_at(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")      # no 0E.csv in here
    monkeypatch.setattr(config, "SHARED_DIR", tmp_path / "shared")


def test_missing_0E_writes_pending_doc_instead_of_crashing(tmp_path, monkeypatch):
    _point_paths_at(tmp_path, monkeypatch)
    cross_check.main()                                                 # must not raise
    doc = (tmp_path / "docs" / "cross_check.md").read_text(encoding="utf-8")
    assert "[PENDING: 0E.csv" in doc


def test_missing_0E_never_overwrites_an_existing_result(tmp_path, monkeypatch):
    _point_paths_at(tmp_path, monkeypatch)
    doc = tmp_path / "docs" / "cross_check.md"
    doc.write_text("real result", encoding="utf-8")
    cross_check.main()
    assert doc.read_text(encoding="utf-8") == "real result"
