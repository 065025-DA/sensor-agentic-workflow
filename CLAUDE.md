# Project context for Claude Code

Group project (FORE School of Management): an **agentic workflow on sensor data**. Team: Divisha, Archit, Sana.
Read `README.md`, `docs/12_TEAM_PLAN.md` and `docs/Team_Guide.pdf` for the full plan.

## Rules
- **Superpowers skills are mandatory** (professor's instruction): brainstorming before building, writing-plans,
  test-driven-development for every Python change, systematic-debugging for errors,
  verification-before-completion before saying anything is done, requesting-code-review at the end.
  Save specs in `docs/superpowers/specs/`, plans in `docs/superpowers/plans/`, reviews in `docs/superpowers/reviews/`.
- Each member works only on **their own branch**; never push to `main`.
- Code must be simple, modular and well commented; the member must be able to explain every line in the viva.
- Commit small and often with clear messages.

## Machines
- Divisha: **college Windows desktop** (32 GB RAM). Be moderate with resources: one KNIME run at a time,
  KNIME memory capped at 8 GB, install nothing that is not needed, nothing system-wide (no admin).
  Ollama models live in Docker inside the Ubuntu (WSL) environment of this PC.
- Archit and Sana: 8 GB laptops; they use `--reuse-features` and small models.

## Divisha's part (branch `divisha-features-model`)
1. KNIME `01_feature_engine`, full version: `docs/13_KNIME_BUILD_GUIDE.md` section 13.1 (component "Window Features":
   Column Filter, Row Filter, Math Formula, GroupBy, Column Renamer, Row Filter, Python Script with
   `knime/scripts/fft_features.py`, Joiner, Column Filter).
2. KNIME `03_model_training`, full version: section 13.2 (5 readers, Constant Value Column, Concatenate,
   Math Formula block split, Row Splitter, Random Forest Learner/Predictor, Scorer, writers, Model Writer).
3. `python main.py train-model` runs 01 on the five real files `data/raw/0E..4E.csv`, then 03.
4. `python main.py share`, then commit and push `shared/`.
5. Tests: `tests/test_fft_features.py` for the FFT functions (test-first).
6. Later: final runs (`python main.py batch`) after Archit pushes workflow 02 and `config/college.env`.

Useful commands (PowerShell, from the project folder):
```
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\activate
python main.py check
python -m pytest
```
