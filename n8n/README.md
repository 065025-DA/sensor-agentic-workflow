# n8n workflow (built by Sana)

`sensor_workflow.json` is the 8-box workflow from docs/07_N8N_SETUP.md, built by Sana in n8n and exported.

| # | Box | What it does |
|---|---|---|
| 1 | When clicking 'Execute workflow' | start a run by hand |
| 2 | Schedule Trigger | start a run every hour (only when the workflow is active) |
| 3 | HTTP Request | POST `http://localhost:5000/run` (api.py runs the agents and KNIME) |
| 4 | Is it CRITICAL? | `{{ $json.action.level }}` equals CRITICAL |
| 5 | CRITICAL alert e-mail | Send Email (SMTP, Gmail app password): "URGENT: shaft unbalance" |
| 6 | Is it WATCH? | `{{ $json.action.level }}` equals WATCH |
| 7 | WATCH notice | field `notice` |
| 8 | NORMAL log | field `log` |

## Using it
1. `python api.py`, then `npx n8n`, open http://localhost:5678.
2. Workflow menu → Import from file → `sensor_workflow.json`.
3. Open box 5: choose your SMTP credential (host `smtp.gmail.com`, port 465, SSL on, Gmail address +
   app password) and replace the placeholder From / To addresses with real ones.

Notes:
- The e-mail addresses in the file are placeholders, so no personal address is published.
- Box 8 (NORMAL log) was on Sana's canvas (see `results/screenshots/n8n/`) but not saved before export;
  it was added back to this file exactly as specified in docs/07 §7.3.
- Light mode (Sana's laptop): `.env` has `KNIME_MODE=simulate` and the HTTP body uses
  `"reuse_features": true, "offline": true`. Those runs say SIMULATED and are not results.
  On the college computer set `"offline": false` and use real KNIME.
