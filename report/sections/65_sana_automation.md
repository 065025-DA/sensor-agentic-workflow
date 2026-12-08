## 7.4 Automation

The workflow was automated in n8n with eight nodes (`n8n/sensor_workflow.json`):

| # | Node | Role |
|---|---|---|
| 1 | Manual Trigger | starts a run on request |
| 2 | Schedule Trigger | starts a run every hour when the workflow is active |
| 3 | HTTP Request | POST to the Flask API `http://localhost:5000/run`, which ran the five agents and the KNIME workflows |
| 4 | If "Is it CRITICAL?" | tested `action.level` |
| 5 | Send Email (Gmail) | sent the alert "URGENT: shaft unbalance" with the file, probability, severity and run folder |
| 6 | If "Is it WATCH?" | tested `action.level` on the remaining results |
| 7 | Edit Fields "WATCH notice" | recorded the notice |
| 8 | Edit Fields "NORMAL log" | recorded the normal result and operating state |

One n8n execution therefore ran the complete chain: the agents, the KNIME analysis and the action, and exactly one
of the three branches was taken.

The automation was tested on a laptop in light mode: the real KNIME feature files from `shared/` were reused,
the KNIME analysis was replaced by its Python stand-in, and the language and Jev models were switched off (rule
fallbacks). Runs made in this way were labelled SIMULATED in their logs and were used only to demonstrate the
automation, never as results. In this mode the API returned NORMAL for 0E (P = 0.00), WATCH for 2E (P = 0.93,
moderate) and CRITICAL for 4E (P = 1.00, severe), so all three n8n branches were exercised.

![n8n canvas after a CRITICAL run on 4E (light mode)](results/screenshots/n8n/01_canvas_and_critical_run.png){width=100%}

![n8n run on 0E ending in the NORMAL branch (light mode)](results/screenshots/n8n/02_normal_run_0E.png){width=100%}

![Alert e-mail received for 4E: "4E.csv P = 1, severity severe"](results/screenshots/n8n/03_critical_alert_email.jpeg){width=35%}

[PENDING: final n8n demonstration on the college computer with the full models — Sana and Divisha]
