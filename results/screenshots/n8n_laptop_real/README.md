# Real n8n run on Sana's laptop (10 Dec 2026)

A real run, not simulated: `KNIME_MODE=manual`. n8n called `api.py`, and workflow
`02_analysis_engine` was executed in KNIME on Windows, reading Divisha's shared features and
trained model from `knime_io`. Body: `{"input_file": "3E.csv", "reuse_features": true, "offline": true}`.

Result (run folder `runs/2026-12-10_12-16-52`): engine **KNIME (run manually in the KNIME window)**,
3E.csv, P(unbalanced) = 1.0, severity **high**, true level 3, action **CRITICAL**, e-mail sent.
`offline: true` means the agents' text used templates and rules (no LLM); the numbers come from KNIME.

| File | Shows |
|---|---|
| 01_n8n_canvas_critical_run_email_sent.png | n8n canvas after the run: CRITICAL branch green, e-mail node succeeded |
| 02_http_request_result_level_and_engine.png | API reply: level CRITICAL, engine KNIME (manual) |
| 03_http_request_result_severity_and_run_folder.png | API reply: severity high, run folder, true level 3 |
| 04_knime_02_analysis_engine.png | Workflow 02 open in KNIME (Modern UI) |
| 05_critical_alert_email_received.jpeg | The alert e-mail received on the phone |

Privacy: the recipient address in 01 is covered and the browser tab bar was cropped off.
