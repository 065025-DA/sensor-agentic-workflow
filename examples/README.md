# Example outputs (SYNTHETIC data + KNIME SIMULATOR, for illustration only)

These files show the *format* the workflow produces. They were generated from synthetic test files
(`python main.py make-sample`) with `--knime-mode simulate` (a Python stand-in for KNIME) and offline
agents. Every log says "SIMULATED".

- `sample_run_3E/`: one complete run folder (five agent .md files, summary, control.csv sent to KNIME, ticket, plots, KNIME results)
- `sample_batch_results.md`: decisions for 0E to 4E compared with the true level
- `sample_severity_model_report.md`: Random Forest report

The results in the report must come from the real Kaggle data processed by the real KNIME workflows.
Save those in `results/` (see docs/01_STEP_BY_STEP_GUIDE.md, phase 9).
