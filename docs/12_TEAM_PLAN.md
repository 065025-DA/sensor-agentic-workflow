# 12. Team plan (three members)

Everyone sets up the project (guide phases 0 to 3) and runs one file. After that, each member owns one area, is the expert on it in the viva, and reviews one other area.

| Member | Owns | Explains in the viva | Report sections |
|---|---|---|---|
| **A** | data + signal processing: `data_loader.py`, `windowing.py`, **`fft_analysis.py`**, `zscore_analysis.py`, `states.py` | FFT line by line, z-score, speed states | 3, 4, 6.1 to 6.4 |
| **B** | agents + decisions: `agents.py`, `jev_client.py`, `strategy.py`, `pipeline.py`, `report_writer.py` | architecture, crewAI agents, Jev, .md logging | 5, 6.3, 6.6 |
| **C** | model + automation + results: `severity_model.py`, `actions.py`, `api.py`, n8n, batch runs | Random Forest, actions, n8n demo, results | 6.5, 7, 8 |

Everyone must still be able to explain the FFT basics (the 1x peak, Hann window, 0.5 Hz resolution): the brief makes it compulsory.

## Suggested schedule

| Day | Work |
|---|---|
| 1 | Phases 0 to 3 on every laptop; data downloaded |
| 2 | Phase 4: data understanding together; notes for report section 4 |
| 3 | Phases 5 and 6: train the model, batch run on real data, tune only if needed (and log why) |
| 4 | Phase 7: n8n demo + screenshots; one run with LLM and Jev both ON |
| 5 | Report draft (each member writes their sections) |
| 6 | Review, push results to GitHub, viva practice with docs/10 |

## Git workflow

```bash
git pull                     # always start with the latest version
# ...work...
git add <files>
git commit -m "short description of the change"
git push
```

Add teammates as collaborators: GitHub repo → **Settings → Collaborators → Add people**.
