"""
main.py
=======
Command-line entry point. Every task in the project starts here.

    python main.py check                      # are the data, Ollama, Jev ready?
    python main.py run --input data/raw/3E.csv   # analyse one file (full agentic run)
    python main.py batch                      # run on 0E..4E and compare with the truth
    python main.py train-model                # train the Random Forest severity model
    python main.py make-sample                # create small synthetic files for testing

Options for run/batch:
    --offline         force template explanations (no LLM) and rule decisions (no Jev)
    --max-seconds N   use only the first N seconds of each file (faster on small laptops)
"""

import argparse
from pathlib import Path

import config


def cmd_check(args):
    from src import agents, jev_client
    files = sorted(p.name for p in config.DATA_DIR.glob("*.csv"))
    print(f"Data folder      : {config.DATA_DIR}")
    print(f"CSV files found  : {files or 'NONE - download the dataset first'}")
    print(f"crewAI LLM       : {config.CREW_LLM_MODEL} -> {'ready' if agents.llm_available() else 'NOT reachable'}")
    print(f"Jev model        : {config.JEV_MODEL} at {config.JEV_BASE_URL} -> "
          f"{'ready' if jev_client.is_available() else 'NOT reachable'}")


def cmd_run(args):
    from src.pipeline import run
    off = False if args.offline else None
    run(Path(args.input), Path(args.baseline) if args.baseline else None,
        use_llm=off, use_jev=off, max_seconds=args.max_seconds)


def cmd_batch(args):
    """Run every evaluation file and write a comparison table (evidence for the report)."""
    from src.pipeline import run
    off = False if args.offline else None
    folder = Path(args.folder)
    rows = []
    for level in range(5):
        path = folder / f"{level}E.csv"
        if not path.exists():
            print(f"skip {path.name} (not found)")
            continue
        r = run(path, folder / config.BASELINE_FILE, use_llm=off, use_jev=off, max_seconds=args.max_seconds)
        rows.append(r)
    lines = ["# Batch results: decision vs truth", "",
             "| File | True level | Methods | P(unbalanced) | Severity | Action | Run folder |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        methods = ", ".join(f"{t[-1]}:{m}" for t, m in r["methods"].items())
        lines.append(f"| {r['file']} | {r['true_unbalance_level']} ({config.UNBALANCE_LEVELS.get(r['true_unbalance_level'])}) "
                     f"| {methods} | {r['p_unbalanced']} | {r['severity']} | {r['action']['level']} | {r['run_folder']} |")
    out = config.RUNS_DIR / "batch_results.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {out}")


def cmd_train(args):
    from src.data_loader import load_sensor_file
    from src.windowing import build_window_table
    from src import severity_model
    folder = Path(args.folder)
    tables = {}
    for level in range(5):
        path = folder / f"{level}E.csv"
        if path.exists():
            print(f"windowing {path.name} ...")
            tables[level] = build_window_table(load_sensor_file(path, args.max_seconds))
    if len(tables) < 2:
        raise SystemExit("Need at least two of 0E..4E to train.")
    m = severity_model.train(tables)
    print(f"Test accuracy: {m['accuracy']}  (report: models/severity_model_report.md)")


def cmd_sample(args):
    from tools.make_sample_data import make_all
    make_all(config.SAMPLE_DIR, seconds=args.seconds)


def main():
    p = argparse.ArgumentParser(description="Agentic sensor-data workflow")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("check").set_defaults(func=cmd_check)

    r = sub.add_parser("run")
    r.add_argument("--input", required=True)
    r.add_argument("--baseline", default=None)
    r.add_argument("--offline", action="store_true")
    r.add_argument("--max-seconds", type=float, default=None)
    r.set_defaults(func=cmd_run)

    b = sub.add_parser("batch")
    b.add_argument("--folder", default=str(config.DATA_DIR))
    b.add_argument("--offline", action="store_true")
    b.add_argument("--max-seconds", type=float, default=None)
    b.set_defaults(func=cmd_batch)

    t = sub.add_parser("train-model")
    t.add_argument("--folder", default=str(config.DATA_DIR))
    t.add_argument("--max-seconds", type=float, default=None)
    t.set_defaults(func=cmd_train)

    s = sub.add_parser("make-sample")
    s.add_argument("--seconds", type=float, default=240)
    s.set_defaults(func=cmd_sample)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
