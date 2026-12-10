"""
make_results.py
===============
Purpose : build the results table and the two report charts from Divisha's final runs.

Run (from the project folder):   python -m tools.make_results
Reads:   results/final_runs/batch_results.md   (one row per file: P, severity, action, run folder)
         results/final_runs/<run folder>/window_results.csv   (KNIME's per-window z-scores)
Writes:  results/results_table.xlsx
         results/charts/anomaly_rate_by_level.png
         results/charts/decision_vs_true_level.png

While the final runs are not there yet, every missing value is written as "PENDING"
and the charts say so, so no invented number can slip into the report.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")                     # draw to files, no window needed
import matplotlib.pyplot as plt
import pandas as pd

import config

PENDING = "PENDING"
FILES = [f"{level}E.csv" for level in range(5)]
COLUMNS = ["file", "true_level", "zscore_anomaly_rate", "fft_anomaly_rate",
           "p_unbalanced", "severity", "action", "run_folder"]
ACTION_ORDER = ["NORMAL", "WATCH", "CRITICAL"]

# Colours: the first two slots of a colour-blind-checked palette (blue, orange).
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#1f1f1f", "#6b6b6b", "#e5e5e5"


def parse_batch_results(text):
    """Read the Markdown table of batch_results.md into a DataFrame (one row per file)."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 7 and cells[0].endswith(".csv"):          # data rows start with the file name
            rows.append({"file": cells[0], "p_unbalanced": float(cells[3]),
                         "severity": cells[4], "action": cells[5], "run_folder": cells[6]})
    return pd.DataFrame(rows)


def anomaly_rates(windows, threshold=config.Z_THRESHOLD):
    """
    Share of windows flagged by each method, counting a window as unusual when
    ANY of the three sensors has z above the threshold.
    Returns (z-score rate using RMS, FFT rate using the 1x peak).
    """
    z_rms = windows[[f"z_rms_{k}" for k in (1, 2, 3)]]
    z_fft = windows[[f"z_fft_{k}" for k in (1, 2, 3)]]
    return float((z_rms > threshold).any(axis=1).mean()), float((z_fft > threshold).any(axis=1).mean())


def build_table(final_runs_dir):
    """One row per file 0E..4E; anything not yet available is PENDING."""
    final_runs_dir = Path(final_runs_dir)
    table = pd.DataFrame({"file": FILES, "true_level": range(5)})
    for col in COLUMNS[2:]:
        table[col] = PENDING
    table = table.astype(object)

    batch_file = final_runs_dir / "batch_results.md"
    if not batch_file.exists():
        return table
    batch = parse_batch_results(batch_file.read_text(encoding="utf-8")).set_index("file")

    for i, name in enumerate(table["file"]):
        if name not in batch.index:
            continue
        run_dir = final_runs_dir / batch.at[name, "run_folder"]
        # Use a row only if its run folder was copied too, so we can check how it was made.
        if not run_dir.is_dir():
            continue
        # A run made with the KNIME stand-in says SIMULATED in its agent logs:
        # such numbers are for testing only and must never become results.
        if any("SIMULATED" in md.read_text(encoding="utf-8") for md in run_dir.glob("*.md")):
            table.at[i, "action"] = "SIMULATED run (not used)"
            continue
        for col in ("p_unbalanced", "severity", "action", "run_folder"):
            table.at[i, col] = batch.at[name, col]
        windows_file = run_dir / "window_results.csv"
        if windows_file.exists():
            z_rate, fft_rate = anomaly_rates(pd.read_csv(windows_file))
            table.at[i, "zscore_anomaly_rate"], table.at[i, "fft_anomaly_rate"] = z_rate, fft_rate
    return table


def _pending_chart(path, title):
    """A placeholder figure that clearly says the data is not there yet."""
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.axis("off")
    ax.set_title(title, color=INK, loc="left")
    ax.text(0.5, 0.5, "PENDING: final runs (Divisha)\nre-run: python -m tools.make_results",
            ha="center", va="center", fontsize=13, color=MUTED, transform=ax.transAxes)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _style(ax):
    """Quiet axes: light grid, no box, so the data stands out."""
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED)


def chart_anomaly_rates(table, path):
    title = "Share of windows flagged, by unbalance level"
    done = table[table["fft_anomaly_rate"] != PENDING]
    if done.empty:
        return _pending_chart(path, title)
    fig, ax = plt.subplots(figsize=(7, 4))
    x = done["true_level"].astype(int)
    for offset, col, color, label in ((-0.2, "zscore_anomaly_rate", BLUE, "z-score (RMS)"),
                                      (0.2, "fft_anomaly_rate", ORANGE, "FFT (1x peak)")):
        values = done[col].astype(float) * 100
        ax.bar(x + offset, values, width=0.38, color=color, label=label, edgecolor="white", linewidth=2)
    ax.set_xticks(range(5), [f"{lvl}E" for lvl in range(5)])
    ax.set_xlabel("file (true unbalance level)", color=MUTED)
    ax.set_ylabel("windows flagged (%)", color=MUTED)
    ax.set_ylim(0, 100)
    ax.set_title(title, color=INK, loc="left")
    ax.legend(frameon=False, loc="upper left")
    _style(ax)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def score_label(p):
    """Label for a point on the decision chart. With Jev unavailable the value is the
    heuristic unbalance score min(1, flagged share / 0.5), not a probability, so it is not called "P"."""
    return f"score {float(p):.2f}"


def chart_decisions(table, path):
    title = "Action chosen vs true unbalance level"
    done = table[table["action"] != PENDING]
    if done.empty:
        return _pending_chart(path, title)
    fig, ax = plt.subplots(figsize=(7, 4))
    y = done["action"].map(ACTION_ORDER.index)
    ax.plot(done["true_level"], y, color=BLUE, linewidth=2, marker="o", markersize=9)
    for lvl, yy, p in zip(done["true_level"], y, done["p_unbalanced"]):
        ax.annotate(score_label(p), (lvl, yy), textcoords="offset points", xytext=(0, 10),
                    ha="center", color=INK, fontsize=9)
    ax.set_xticks(range(5), [f"{lvl}E" for lvl in range(5)])
    ax.set_yticks(range(3), ACTION_ORDER)
    ax.set_ylim(-0.5, 2.6)
    ax.set_xlabel("file (true unbalance level)", color=MUTED)
    ax.set_title(title, color=INK, loc="left")
    _style(ax)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


VALIDATION_SOURCE = "Archit's validation run (3E, KNIME 02)"


def validation_table(csv_path):
    """
    Archit's control-switch experiment on 3E (results/archit_validation_summary.csv):
    KNIME 02 was run twice on the same 837 windows, once with FFT for all sensors and
    once with sensor 1 switched to the z-score. Returns the share of windows flagged
    in each run, per sensor and for "any sensor", as percentages.
    """
    raw = pd.read_csv(csv_path, dtype={"sensor": str})
    return pd.DataFrame({
        "sensor": [f"Sensor {s}" if s.isdigit() else "Any sensor" for s in raw["sensor"]],
        "windows": raw["windows"],
        "all_fft_flags": raw["fft_flags"],
        "sensor1_zscore_flags": raw["switched_flags"],
        "all_fft_pct": raw["fft_flags"] / raw["windows"] * 100,
        "sensor1_zscore_pct": raw["switched_flags"] / raw["windows"] * 100,
        "source": VALIDATION_SOURCE,
    })


def chart_validation(table, path):
    """Grouped bars: windows flagged with all-FFT vs with sensor 1 switched to the z-score."""
    fig, ax = plt.subplots(figsize=(7, 4))
    x = range(len(table))
    for offset, col, color, label in ((-0.2, "all_fft_pct", ORANGE, "all sensors FFT (1x peak)"),
                                      (0.2, "sensor1_zscore_pct", BLUE, "sensor 1 switched to z-score (RMS)")):
        ax.bar([i + offset for i in x], table[col], width=0.38, color=color, label=label,
               edgecolor="white", linewidth=2)
    # Label only sensor 1, the one sensor whose method was changed.
    for offset, col in ((-0.2, "all_fft_pct"), (0.2, "sensor1_zscore_pct")):
        ax.annotate(f"{table[col][0]:.1f} %", (offset, table[col][0]), textcoords="offset points",
                    xytext=(0, 4), ha="center", color=INK, fontsize=9)
    ax.set_xticks(list(x), table["sensor"])
    ax.set_ylabel("windows flagged (%)", color=MUTED)
    ax.set_ylim(0, 100)
    ax.set_title("3E, 837 windows: effect of the method choice on KNIME's flags", color=INK, loc="left")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    ax.text(0, -0.2, f"Source: {VALIDATION_SOURCE}, results/archit_validation_summary.csv",
            transform=ax.transAxes, color=MUTED, fontsize=8)
    _style(ax)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    results = Path(config.PROJECT_ROOT) / "results"
    (results / "charts").mkdir(parents=True, exist_ok=True)
    table = build_table(results / "final_runs")
    validation = validation_table(results / "archit_validation_summary.csv")
    with pd.ExcelWriter(results / "results_table.xlsx") as writer:
        table.to_excel(writer, sheet_name="final runs", index=False)
        validation.to_excel(writer, sheet_name="Archit validation 3E", index=False)
    chart_anomaly_rates(table, results / "charts" / "anomaly_rate_by_level.png")
    chart_decisions(table, results / "charts" / "decision_vs_true_level.png")
    chart_validation(validation, results / "charts" / "validation_3E_fft_vs_zscore.png")
    print(validation.round(1).to_string(index=False))
    pending = int((table == PENDING).to_numpy().sum())
    print(table.to_string(index=False))
    print(f"\n{pending} cells PENDING -> results/results_table.xlsx and results/charts/")


if __name__ == "__main__":
    main()
