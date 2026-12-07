# College handover

1. Import Archit's executed 02_analysis_engine.knwf into sensor_project. Reconfigure all three CSV Readers, Model Reader and both CSV Writers to the college repository's knime_io folder: control.csv, features_baseline.csv, features_input.csv, severity_rf_model.zip, states.csv, window_results.csv.
2. Copy config/college.env to .env; set actual KNIME executable and workflow directory. Check that the required Ollama models and endpoint are reachable with python main.py check.
3. Run python -m pytest. Run python main.py batch --reuse-features with real shared/ features and model. For manual mode add --knime-mode manual, reset affected nodes and execute each time before pressing Enter.
4. Preserve actual run folders and batch summary; update docs/validation.md with the five outcomes and model sources. Explicitly label fallbacks and never submit simulated runs as final evidence.
