# 12. Team plan (three members, submission 8 December)

## Roles

| Member | Owns | Explains in the viva | Report sections |
|---|---|---|---|
| **A** | KNIME `01_feature_engine` + the FFT script | windowing, RMS via GroupBy, FFT line by line | 3, 4, 6.1, 6.4 |
| **B** | KNIME `02_analysis_engine` + `03_model_training` | k-Means states, z-scores, Rule Engine, Random Forest | 6.2, 6.5, 7.1, 7.3 |
| **C** | agents + Jev + n8n: `src/`, `api.py`, n8n | architecture, how agents steer KNIME (`control.csv`), Jev, actions, n8n demo | 5, 6.3, 6.6, 7.2, 7.4 |

Everyone must still be able to explain the FFT basics (the 1x peak, Hann window, 0.5 Hz resolution) and the overall flow.

## Schedule

| When | Who | Work | Done when |
|---|---|---|---|
| **6 Dec evening** | all | Phase 0 to 3 of `docs/01`: install Python, KNIME + Python extension, Ollama, Node; clone; download data | `python main.py check` lists the data |
| **7 Dec morning** | A + B on one laptop, C watching | Build the three KNIME workflows with `docs/13` on the sample data | all nodes green; `.knwf` exported and pushed |
| **7 Dec morning** | C | Ollama models pulled, `.env` set, test `python main.py run --input data/sample/3E.csv --knime-mode manual` | five .md files in a run folder |
| **7 Dec afternoon** | all | Phase 5 to 7: batch mode, `train-model` and `batch` on the **real** data; tuning only if 0E is not NORMAL | `runs/batch_results.md` on real data |
| **7 Dec evening** | C | n8n demo + screenshots; one run with LLM and Jev ON | n8n screenshots |
| **7 Dec evening** | A, B | KNIME screenshots, Scorer view, report sections 3, 4, 6 | drafts |
| **8 Dec morning** | all | finish report, push `results/`, practise `docs/10` in pairs | submitted on Moodle |

If time runs out: the Jev model and crewAI LLM are optional at run time (rule fallbacks keep everything working and the logs say so), but KNIME, the five .md logs, `control.csv` and n8n must be shown.

## Git

```bash
git pull                     # always start with the latest version
git add <files>
git commit -m "short description"
git push
```

Add teammates: GitHub repo → **Settings → Collaborators → Add people**.
