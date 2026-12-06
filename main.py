"""
main.py
=======
Command-line entry point. Every task in the project starts here.

    python main.py check                         # data, KNIME, Ollama, Jev ready?
    python main.py train-model                   # KNIME: features for 0E-4E, then Random Forest
    python main.py run --input data/raw/3E.csv   # one full agentic run (agents + KNIME)
    python main.py batch                         # run 0E..4E and compare with the truth
    python main.py make-sample                   # small synthetic files for testing

Options:
    --offline            template explanations (no LLM) and rule decisions (no Jev)
    --knime-mode MODE    batch (default) | manual | simulate (testing only)
"""

import argparse
import shutil
from pathlib import Path

import config


def _apply_mode(args):
    if getattr(args, "knime_mode", None):
        config.KNIME_MODE = args.knime_mode


def cmd_check(args):
    from src import agents, jev_client
    files = sorted(p.name for p in config.DATA_DIR.glob("*.csv"))
    print(f"Data folder        : {config.DATA_DIR}")
    print(f"CSV files found    : {files or 'NONE - download the dataset first'}")
    print(f"KNIME mode         : {config.KNIME_MODE}")
    print(f"KNIME program      : {config.KNIME_EXECUTABLE} -> "
          f"{'found' if Path(config.KNIME_EXECUTABLE).exists() else 'NOT FOUND (set KNIME_EXECUTABLE in .env)'}")
    for wf in (config.WORKFLOW_FEATURES, config.WORKFLOW_ANALYSIS, config.WORKFLOW_TRAINING):
        d = config.KNIME_WORKFLOWS_DIR / wf
        print(f"KNIME workflow     : {d} -> {'found' if d.exists() else 'NOT FOUND'}")
    print(f"KNIME io folder    : {config.KNIME_IO_DIR}")
    print(f"crewAI LLM         : {config.CREW_LLM_MODEL} -> {'ready' if agents.llm_available() else 'NOT reachable'}")
    print(f"Jev model          : {config.JEV_MODEL} at {config.JEV_BASE_URL} -> "
          f"{'ready' if jev_client.is_available() else 'NOT reachable'}")


def cmd_run(args):
    _apply_mode(args)
    from src.pipeline import run
    off = False if args.offline else None
    run(Path(args.input), Path(args.baseline) if args.baseline else None, use_llm=off, use_jev=off)


def cmd_batch(args):
    """Run every evaluation file and write a comparison table (evidence for the report)."""
    _apply_mode(args)
    from src.pipeline import run
    off = False if args.offline else None
    folder = Path(args.folder)
    rows = []
    for level in range(5):
        path = folder / f"{level}E.csv"
        if not path.exists():
            print(f"skip {path.name} (not found)")
            continue
        rows.append(run(path, folder / config.BASELINE_FILE, use_llm=off, use_jev=off))
    lines = ["# Batch results: decision vs truth", "",
             "| File | True level | Methods | P(unbalanced) | Severity | Action | Run folder |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        methods = ", ".join(f"{t[-1]}:{m}" for t, m in r["methods"].items())
        lines.append(f"| {r['file']} | {r['true_unbalance_level']} ({config.UNBALANCE_LEVELS.get(r['true_unbalance_level'])}) "
                     f"| {methods} | {r['p_unbalanced']} | {r['severity']} | {r['action']['level']} | {r['run_folder']} |")
    config.RUNS_DIR.mkdir(exist_ok=True)
    out = config.RUNS_DIR / "batch_results.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {out}")


def cmd_train(args):
    """
    Model development in KNIME:
      1. run 01_feature_engine on each of 0E..4E and keep its features as
         knime_io/features_level_<k>.csv
      2. run 03_model_training (Random Forest Learner/Predictor/Scorer + Model Writer)
    """
    _apply_mode(args)
    from src import knime_runner
    folder = Path(args.folder)
    baseline = folder / config.BASELINE_FILE
    knime_runner.write_control()
    for level in range(5):
        path = folder / f"{level}E.csv"
        if not path.exists():
            print(f"skip {path.name} (not found)")
            continue
        print(f"features for {path.name} ...")
        knime_runner.prepare_inputs(path, baseline)
        knime_runner.run_workflow(config.WORKFLOW_FEATURES)
        shutil.copyfile(knime_runner.io_path("features_input.csv"),
                        knime_runner.io_path(f"features_level_{level}.csv"))
    knime_runner.run_workflow(config.WORKFLOW_TRAINING)
    _write_model_report(knime_runner)


def _write_model_report(knime_runner):
    acc = knime_runner.read_output("model_accuracy.csv")
    cm = knime_runner.read_output("confusion_matrix.csv")
    acc_col = [c for c in acc.columns if "ccuracy" in c][0]
    accuracy = round(float(acc[acc_col].dropna().iloc[-1]), 3)
    lines = ["# Severity model report (KNIME Random Forest)", "",
             f"- **Test accuracy: {accuracy}** (every third 30-second block held out)", "",
             "## Confusion matrix (rows = true level, columns = predicted level)", "",
             _markdown_table(cm)]
    path = config.KNIME_IO_DIR / "severity_model_report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Test accuracy: {accuracy}  (report: {path})")


def _markdown_table(df):
    """Simple Markdown table without extra libraries; first column = true level."""
    cols = ["true \\ pred"] + [str(c) for c in df.columns[1:]]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        out.append("| " + " | ".join(str(v) for v in row.tolist()) + " |")
    return "\n".join(out)


def cmd_sample(args):
    from tools.make_sample_data import make_all
    make_all(config.SAMPLE_DIR, seconds=args.seconds)


def main():
    p = argparse.ArgumentParser(description="Agentic sensor-data workflow (KNIME engine)")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("check").set_defaults(func=cmd_check)

    for name, func in (("run", cmd_run), ("batch", cmd_batch), ("train-model", cmd_train)):
        sp = sub.add_parser(name)
        if name == "run":
            sp.add_argument("--input", required=True)
            sp.add_argument("--baseline", default=None)
        else:
            sp.add_argument("--folder", default=str(config.DATA_DIR))
        if name != "train-model":
            sp.add_argument("--offline", action="store_true")
        sp.add_argument("--knime-mode", choices=["batch", "manual", "simulate"], default=None)
        sp.set_defaults(func=func)

    s = sub.add_parser("make-sample")
    s.add_argument("--seconds", type=float, default=240)
    s.set_defaults(func=cmd_sample)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
