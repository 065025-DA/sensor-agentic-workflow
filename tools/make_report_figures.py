"""
make_report_figures.py
======================
Two report figures (Divisha) made from the final college runs in results/final_runs/:

  (a) results/figures/speed_states.png
      The three speed states that KNIME's k-Means found on the healthy file
      (centres from knime_io/states.csv) and how many windows of every file fell in each state.
  (b) results/figures/spectrum_0E_vs_4E.png
      Amplitude spectrum of one 2-second raw window from 0E (healthy) and from 4E (severe
      unbalance) at the same speed, with the 1x rotation frequency marked.

The spectrum uses amplitude_spectrum() from knime/scripts/fft_features.py, i.e. the same
tested function KNIME uses, so the figure shows exactly what the feature engine measures.

Run from the project folder:  python -m tools.make_report_figures
"""

import importlib.util
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                            # write PNG files, no window
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config                                    # noqa: E402  (needs ROOT on the path)

FS = config.SAMPLING_RATE_HZ                     # 4096 samples per second
N = int(config.WINDOW_SECONDS * FS)              # 8192 samples per 2-second window
SKIP = int(config.SKIP_SECONDS * FS)             # 40960 start-up samples ignored
FINAL_RUNS = ROOT / "results" / "final_runs"
FIGURES = ROOT / "results" / "figures"
STATE_ORDER = ["low_speed", "medium_speed", "high_speed"]

# fft_features.py lives in knime/scripts (not a package), so load it by its file path
_spec = importlib.util.spec_from_file_location("fft_features", ROOT / "knime" / "scripts" / "fft_features.py")
fft = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fft)


def window_start_row(window_id):
    """First raw data row of a window: skip the start-up, then one window per window_id."""
    return SKIP + int(window_id) * N


def matching_windows(healthy, faulty, state, target_rpm):
    """window_id in each file whose mean speed is closest to target_rpm within one speed state."""
    picks = []
    for table in (healthy, faulty):
        same_state = table[table["state"] == state]
        closest = (same_state["rpm_mean"] - target_rpm).abs().idxmin()
        picks.append(int(same_state.loc[closest, "window_id"]))
    return tuple(picks)


def run_results(level):
    """window_results.csv of the final run for one level (folder name starts with e.g. '4E_')."""
    folder = next(FINAL_RUNS.glob(f"{level}E_*"))
    return pd.read_csv(folder / "window_results.csv")


def read_window(csv_path, window_id, column):
    """The 8192 raw samples of one window and one sensor, read straight from the dataset."""
    start = window_start_row(window_id)
    rows = pd.read_csv(csv_path, usecols=[column], skiprows=range(1, start + 1), nrows=N)
    return rows[column].to_numpy()


def speed_states_figure(states_csv, out):
    """(a) speed-state centres and windows per state for all five files."""
    centres = pd.read_csv(states_csv).sort_values("rpm_centre")["rpm_centre"].tolist()
    healthy = run_results(0)
    counts = pd.DataFrame({f"{lv}E": run_results(lv)["state"].value_counts() for lv in range(5)})
    counts = counts.reindex(STATE_ORDER).fillna(0)

    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4))
    for state in STATE_ORDER:                    # left: speed of every 0E window, coloured by state
        part = healthy[healthy["state"] == state]
        left.hist(part["rpm_mean"], bins=40, alpha=0.8, label=state)
    for name, rpm in zip(STATE_ORDER, centres):  # dashed line = k-Means centre from states.csv
        left.axvline(rpm, color="black", linestyle="--", linewidth=1)
        left.text(rpm, left.get_ylim()[1] * 0.95, f" {rpm:.0f}", fontsize=8)
    left.set_xlabel("Mean speed of window (rpm)")
    left.set_ylabel("Windows in 0E (healthy)")
    left.set_title("Speed states found by KNIME k-Means")
    left.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=8)  # below the plot

    counts.T.plot.bar(ax=right, rot=0)           # right: windows per state in every file
    right.set_xlabel("File (unbalance level)")
    right.set_ylabel("Windows")
    right.set_ylim(0, counts.values.max() * 1.25)  # head-room so the legend does not hide bars
    right.legend(loc="upper center", ncol=3, fontsize=8)
    right.set_title("Windows per speed state")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return centres, counts


def spectrum_figure(out, sensor="Vibration_1", state="high_speed", target_rpm=None, max_hz=120):
    """(b) spectrum of one 0E and one 4E window at the same speed, 1x peak marked."""
    healthy, faulty = run_results(0), run_results(4)
    if target_rpm is None:                       # default: middle of the chosen state in 0E
        target_rpm = healthy.loc[healthy["state"] == state, "rpm_mean"].median()
    ids = matching_windows(healthy, faulty, state, target_rpm)

    fig, ax = plt.subplots(figsize=(9, 4))
    facts = []
    for level, table, wid, colour in ((0, healthy, ids[0], "tab:green"), (4, faulty, ids[1], "tab:red")):
        rpm = float(table.loc[table["window_id"] == wid, "rpm_mean"].iloc[0])
        signal = read_window(config.DATA_DIR / f"{level}E.csv", wid, sensor)
        freqs, amps = fft.amplitude_spectrum(signal, FS)
        f_rot = rpm / 60.0                       # 1x = rotation frequency in Hz
        peak = fft.amplitude_at(freqs, amps, f_rot)
        keep = freqs <= max_hz
        ax.plot(freqs[keep], amps[keep], color=colour, linewidth=1,
                label=f"{level}E window {wid} ({rpm:.0f} rpm): 1x amplitude {peak:.4f}")
        ax.axvline(f_rot, color=colour, linestyle=":", linewidth=1)
        facts.append({"file": f"{level}E", "window_id": wid, "rpm": rpm, "f_1x_hz": f_rot, "amp_1x": peak})
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel(f"{sensor} amplitude")
    ax.set_title("Spectrum of one 2-second window: healthy (0E) vs severe unbalance (4E); dotted = 1x")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return facts


def read_accuracy(path):
    """(accuracy, Cohen's kappa) from KNIME's Scorer table: only its last, overall row has them."""
    overall = pd.read_csv(path).dropna(subset=["Accuracy"]).iloc[-1]
    return float(overall["Accuracy"]), float(overall["Cohen's kappa"])


def confusion_matrix_figure(matrix_csv, accuracy_csv, out):
    """(c) Random Forest test confusion matrix: rows = true level, columns = predicted level."""
    matrix = pd.read_csv(matrix_csv, index_col=0)        # KNIME Scorer: row = true, column = predicted
    accuracy, kappa = read_accuracy(accuracy_csv)
    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    image = ax.imshow(matrix.values, cmap="Blues")
    for i in range(matrix.shape[0]):                     # write the count in every cell
        for j in range(matrix.shape[1]):
            value = matrix.iat[i, j]
            ax.text(j, i, str(value), ha="center", va="center",
                    color="white" if value > matrix.values.max() / 2 else "black")
    ax.set_xticks(range(matrix.shape[1]), labels=matrix.columns)
    ax.set_yticks(range(matrix.shape[0]), labels=matrix.index)
    ax.set_xlabel("Predicted unbalance level")
    ax.set_ylabel("True unbalance level")
    ax.set_title(f"Random Forest on test windows\naccuracy {accuracy:.3f}, Cohen's kappa {kappa:.3f}")
    fig.colorbar(image, ax=ax, label="Windows")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return accuracy, kappa


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    print("accuracy, kappa:", confusion_matrix_figure(ROOT / "shared" / "confusion_matrix.csv",
                                                      ROOT / "shared" / "model_accuracy.csv",
                                                      FIGURES / "confusion_matrix.png"))
    centres, counts = speed_states_figure(ROOT / "knime_io" / "states.csv", FIGURES / "speed_states.png")
    print("speed-state centres (rpm):", [round(c, 1) for c in centres])
    print(counts.astype(int).to_string())
    for fact in spectrum_figure(FIGURES / "spectrum_0E_vs_4E.png"):
        print(fact)


if __name__ == "__main__":
    main()
