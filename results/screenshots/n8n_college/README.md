The college n8n (2.35.5) is an older version than the one Sana's workflow was built in, so in the college copy the two If nodes were recreated with identical conditions and the schedule trigger was removed.

The run on 10 Dec 2026 (started 16:48, decision returned 16:55, run folder [`results/final_runs/n8n_3E_2026-12-10_16-48-36`](../../final_runs/n8n_3E_2026-12-10_16-48-36/00_run_summary.md), copied from `runs/2026-12-10_16-48-36`) reached the CRITICAL branch on real 3E data, with KNIME run manually, crewAI on llama3.2 and the Jev rule fallback. The e-mail node then timed out, so no e-mail was sent: it uses a dummy credential, and outbound connections from Docker/WSL are blocked on the college PC, most likely by the firewall (web and mail ports both time out there, while Windows itself can connect).

- `01_workflow.png`: the executed workflow, CRITICAL branch taken, e-mail node failed
- `02_http_result.png`: the decision returned by `api.py`
- `03_prepared_email.png`: the prepared e-mail and the node's error
