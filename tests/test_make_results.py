"""Tests for tools/make_results.py: the results table built from the final runs."""

import pandas as pd

from tools.make_results import PENDING, anomaly_rates, build_table, parse_batch_results
from tools import make_results as mr

BATCH_MD = """# Batch results: decision vs truth

| File | True level | Methods | P(unbalanced) | Severity | Action | Run folder |
|---|---|---|---|---|---|---|
| 0E.csv | 0 (none) | 1:fft, 2:fft, 3:fft | 0.0 | none | NORMAL | 2026-12-08_15-00-00 |
| 4E.csv | 4 (severe) | 1:fft, 2:fft, 3:fft | 1.0 | severe | CRITICAL | 2026-12-08_15-05-00 |
"""


def test_parse_batch_results_reads_each_file_row():
    table = parse_batch_results(BATCH_MD)
    assert list(table["file"]) == ["0E.csv", "4E.csv"]
    assert table.loc[1, "p_unbalanced"] == 1.0
    assert table.loc[1, "action"] == "CRITICAL"
    assert table.loc[0, "run_folder"] == "2026-12-08_15-00-00"


def test_anomaly_rates_counts_windows_above_threshold_on_any_sensor():
    windows = pd.DataFrame({
        "z_rms_1": [0, 5, 0, 0], "z_rms_2": [0, 0, 0, 0], "z_rms_3": [0, 0, 0, 0],
        "z_fft_1": [4, 4, 0, 0], "z_fft_2": [0, 0, 9, 0], "z_fft_3": [0, 0, 0, 0],
    })
    zscore_rate, fft_rate = anomaly_rates(windows, threshold=3.0)
    assert zscore_rate == 0.25        # 1 window of 4
    assert fft_rate == 0.75           # 3 windows of 4


def test_build_table_without_final_runs_marks_everything_pending(tmp_path):
    table = build_table(tmp_path / "does_not_exist")
    assert list(table["file"]) == ["0E.csv", "1E.csv", "2E.csv", "3E.csv", "4E.csv"]
    assert list(table["true_level"]) == [0, 1, 2, 3, 4]
    assert (table["action"] == PENDING).all()
    assert (table["fft_anomaly_rate"] == PENDING).all()


def test_build_table_uses_final_runs_when_present(tmp_path):
    (tmp_path / "batch_results.md").write_text(BATCH_MD, encoding="utf-8")
    run = tmp_path / "2026-12-08_15-05-00"
    run.mkdir()
    pd.DataFrame({"z_rms_1": [5, 0], "z_rms_2": [0, 0], "z_rms_3": [0, 0],
                  "z_fft_1": [5, 5], "z_fft_2": [0, 0], "z_fft_3": [0, 0]}
                 ).to_csv(run / "window_results.csv", index=False)

    table = build_table(tmp_path).set_index("file")
    assert table.loc["4E.csv", "action"] == "CRITICAL"
    assert table.loc["4E.csv", "fft_anomaly_rate"] == 1.0
    assert table.loc["4E.csv", "zscore_anomaly_rate"] == 0.5
    assert table.loc["0E.csv", "zscore_anomaly_rate"] == PENDING   # its run folder is missing
    assert table.loc["2E.csv", "action"] == PENDING                # not in batch_results.md


# ---------- Archit's validation run (3E, control-switch experiment) ----------

from tools.make_results import validation_table

VALIDATION_CSV = """sensor,fft_flags,switched_flags,windows
1,607,184,837
2,408,408,837
3,598,598,837
any,672,696,837
"""


def test_validation_table_turns_flag_counts_into_percentages(tmp_path):
    path = tmp_path / "archit_validation_summary.csv"
    path.write_text(VALIDATION_CSV, encoding="utf-8")

    table = validation_table(path).set_index("sensor")

    assert list(table.index) == ["Sensor 1", "Sensor 2", "Sensor 3", "Any sensor"]
    assert round(table.loc["Sensor 1", "all_fft_pct"], 1) == 72.5          # 607 / 837
    assert round(table.loc["Sensor 1", "sensor1_zscore_pct"], 1) == 22.0   # 184 / 837
    assert round(table.loc["Any sensor", "all_fft_pct"], 1) == 80.3        # 672 / 837
    assert (table["source"] == "Archit's validation run (3E, KNIME 02)").all()


# ---------- simulated runs must never become results ----------

def _final_runs_with_4E(tmp_path, log_text):
    (tmp_path / "batch_results.md").write_text(BATCH_MD, encoding="utf-8")
    run = tmp_path / "2026-12-08_15-05-00"
    run.mkdir()
    pd.DataFrame({"z_rms_1": [5], "z_rms_2": [0], "z_rms_3": [0],
                  "z_fft_1": [5], "z_fft_2": [0], "z_fft_3": [0]}).to_csv(run / "window_results.csv", index=False)
    (run / "03_signal_analyst.md").write_text(log_text, encoding="utf-8")


def test_simulated_run_is_not_used_as_a_result(tmp_path):
    _final_runs_with_4E(tmp_path, "- Engine: SIMULATED (Python stand-in, not KNIME - testing only)")
    row = build_table(tmp_path).set_index("file").loc["4E.csv"]
    assert row["action"] == "SIMULATED run (not used)"
    assert row["p_unbalanced"] == PENDING and row["fft_anomaly_rate"] == PENDING


def test_row_without_its_run_folder_stays_pending(tmp_path):
    _final_runs_with_4E(tmp_path, "- Engine: KNIME batch")
    row = build_table(tmp_path).set_index("file").loc["0E.csv"]       # 0E's folder was never copied
    assert row["action"] == PENDING and row["p_unbalanced"] == PENDING


def test_decision_chart_labels_the_heuristic_score_not_a_probability():
    # With Jev unavailable the value is a heuristic score, so the chart must not call it "P".
    assert mr.score_label(0.9269) == "score 0.93"
