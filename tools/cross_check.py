"""
cross_check.py
==============
Purpose : check that KNIME computed the features correctly, by computing the
          same features for the first windows of 0E.csv with the independent
          Python reference (reference_python/) and comparing the two.

Run (from the project folder):   python -m tools.cross_check
Writes:                          docs/cross_check.md

KNIME's numbers come from shared/features_level_0.csv (Divisha's workflow 01 on 0E.csv).
Both sides skip the first 10 seconds (motor start-up) and use 2-second windows,
so window_id 0 means the same 8192 readings on both sides.
"""

from pathlib import Path

import pandas as pd

import config
from reference_python.data_loader import load_sensor_file
from reference_python.windowing import build_window_table

N_WINDOWS = 5                                    # the team guide asks for 5 rows
FEATURES = [f"Vibration_{k}_{name}" for k in (1, 2, 3) for name in ("rms", "amp_1x")] + ["rpm_mean"]


def compare_features(knime_table, python_table, features):
    """
    Put KNIME's and Python's value of every feature side by side, window by window.
    Returns one row per (window, feature) with the absolute difference and the
    difference as a percentage of the Python value.
    """
    # Join on window_id, so rows are matched by window and not by their position.
    both = knime_table.merge(python_table, on="window_id", suffixes=("_knime", "_python"))
    rows = []
    for _, r in both.iterrows():
        for f in features:
            k, p = r[f"{f}_knime"], r[f"{f}_python"]
            rows.append({"window_id": int(r["window_id"]), "feature": f, "knime": k, "python": p,
                         "abs_diff": abs(k - p), "pct_diff": abs(k - p) / abs(p) * 100})
    return pd.DataFrame(rows)


def main():
    out = Path(config.PROJECT_ROOT) / "docs" / "cross_check.md"
    knime_file = config.SHARED_DIR / "features_level_0.csv"
    raw_file = config.DATA_DIR / "0E.csv"

    # On a laptop without the raw data: leave a clearly marked gap instead of crashing,
    # and never overwrite a real result that is already there.
    missing = [str(p) for p in (knime_file, raw_file) if not p.exists()]
    if missing:
        print(f"cross-check skipped, missing: {', '.join(missing)}")
        if not out.exists():
            out.write_text("# Cross-check: KNIME features vs the Python reference\n\n"
                           "[PENDING: 0E.csv download (or shared/features_level_0.csv) — Sana; "
                           "then run `python -m tools.cross_check`]\n", encoding="utf-8")
        return

    knime = pd.read_csv(knime_file).head(N_WINDOWS)
    # load_sensor_file skips the 10-second start-up, then reads the next 10 s (5 windows),
    # not the whole 28-minute file.
    raw = load_sensor_file(raw_file, max_seconds=N_WINDOWS * config.WINDOW_SECONDS)
    python = build_window_table(raw).head(N_WINDOWS)

    table = compare_features(knime, python, FEATURES)
    worst = table["pct_diff"].max()
    lines = [
        "# Cross-check: KNIME features vs the Python reference",
        "",
        "Owner: Sana. Made with `python -m tools.cross_check` (tested in `tests/test_cross_check.py`).",
        "",
        f"The first {N_WINDOWS} windows of `0E.csv` were computed twice: by KNIME workflow 01 "
        "(`shared/features_level_0.csv`, made by Divisha) and by the independent Python code in "
        "`reference_python/`. Both skip the 10-second start-up and use 2-second windows (8192 readings).",
        "",
        "| window | feature | KNIME | Python | abs. difference | difference % |",
        "|---|---|---|---|---|---|",
    ]
    for _, r in table.iterrows():
        lines.append(f"| {r.window_id} | {r.feature} | {r.knime:.6g} | {r.python:.6g} | "
                     f"{r.abs_diff:.2g} | {r.pct_diff:.4f} |")
    lines += [
        "",
        f"**Largest difference: {worst:.4f} %.**",
        "",
        "Expected small differences: KNIME's GroupBy uses the *sample* standard deviation (divides by n-1), "
        "the Python RMS divides by n, a relative difference of about 0.006 % for 8192 readings. "
        "Small differences in the FFT peak search may also appear.",
    ]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"largest difference {worst:.4f} % -> {out}")


if __name__ == "__main__":
    main()
