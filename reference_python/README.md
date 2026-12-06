# reference_python (testing only)

A Python copy of the logic that the KNIME workflows implement (loading, windowing, FFT,
speed states, z-scores, Random Forest). It is **not** the project's engine: KNIME is.

It is used for two things only:
1. `tests/simulate_knime.py` uses it to produce KNIME-shaped output files, so the agent side can be
   tested on a computer without KNIME (`--knime-mode simulate`; such runs are labelled SIMULATED).
2. Cross-checking KNIME's numbers (for example, comparing `features_input.csv` with this code's output).
