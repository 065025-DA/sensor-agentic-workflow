# Agentic Sensor-Data Workflow: rotating shaft unbalance detection

An agentic workflow that **takes sensor data, examines it, decides how to analyse it (z-score or FFT), runs the analysis, decides what the result means, and acts on it**. Every agent writes its reasoning to a Markdown file in a time-stamped folder.

Built with **crewAI** (agents), **n8n** (automation), **SciPy + scikit-learn** (in place of KNIME, as the brief allows) and a **Jev-style decision model** served by Ollama.

> Group project, Agentic AI / Sensor Data. Group of three.

---

## 1. The problem in one paragraph

A motor drives a shaft. If the shaft carries extra weight on one side (an **unbalance**), it wobbles once per turn, which wears out bearings and eventually breaks the machine. Three vibration sensors (three **threads** of data) record the shaft at 4096 readings per second while the speed changes between about 1060 and 1900 RPM. The challenge is the one the professor described: a healthy shaft at high speed vibrates more than a healthy shaft at low speed. **Different speed is a different state, not a fault.** The system must tell "running faster" apart from "unbalanced".

## 2. Architecture

```mermaid
flowchart TD
    N8N["n8n<br/>manual or hourly trigger"] -->|POST /run| API["api.py (Flask)"]
    API --> P["pipeline.py"]
    P --> A1["1. Data Inspector agent<br/>load, check, profile"]
    A1 --> A2["2. Strategy Advisor agent<br/>speed states (KMeans) + evidence<br/>Jev decides: z-score or FFT per thread"]
    A2 --> A3["3. Signal Analyst agent<br/>z-score / FFT vs healthy baseline<br/>of the SAME speed state"]
    A3 --> A4["4. Decision Maker agent<br/>Jev: state, P(unbalanced), severity<br/>+ Random Forest severity model"]
    A4 --> A5["5. Action Officer agent<br/>NORMAL / WATCH / CRITICAL<br/>ticket + action log"]
    A5 -->|decision JSON| N8N2["n8n IF nodes<br/>alert / notice / log"]
    A1 & A2 & A3 & A4 & A5 -.->|one .md each| RUN["runs/YYYY-MM-DD_HH-MM-SS/"]
```

**Who does what**

| Layer | Tool | Job |
|---|---|---|
| Compute | Python, SciPy, scikit-learn | exact, reproducible numbers (FFT, z-scores, KMeans, Random Forest) |
| Decide | Jev-style decision model (`nimble` / `tev1` in Ollama) | typed answers with probabilities: "z-score or FFT?", "unbalanced?", "how severe?" |
| Explain | crewAI agents (text LLM, e.g. `llama3.2`) | turn facts and decisions into readable reasoning, one .md per agent |
| Automate | n8n | triggers runs, routes the result to an alert, notice or log |

If Ollama is not running, every decision falls back to a documented rule and every agent to a template, so a demo never breaks. Each .md file says which source made the decision.

Details: [docs/02_ARCHITECTURE.md](docs/02_ARCHITECTURE.md)

## 3. Dataset

**Vibration Analysis on Rotating Shaft** (Fraunhofer IIS/EAS, CC BY 4.0)
- Kaggle: https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft
- Original: https://fordatis.fraunhofer.de/handle/fordatis/151

Five evaluation files, `0E.csv` (no unbalance) to `4E.csv` (strongest), each about 28 minutes at 4096 Hz with columns `V_in, Measured_RPM, Vibration_1, Vibration_2, Vibration_3`. Why this dataset: [docs/03_DATASET.md](docs/03_DATASET.md)

## 4. Quick start

```bash
git clone https://github.com/065008gif/sensor-agentic-workflow.git
cd sensor-agentic-workflow
python -m venv .venv
# Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt

# put 0E.csv ... 4E.csv in data/raw/  (see data/raw/README.md)

ollama pull llama3.2        # text model for the agents
ollama pull nimble          # Jev-style decision model (small laptop: tev1:0.8b)

python main.py check                          # is everything ready?
python main.py train-model                    # Random Forest severity model
python main.py run --input data/raw/3E.csv    # one full agentic run
python main.py batch                          # all five files + comparison table
```

No data yet? `python main.py make-sample` creates small **synthetic** test files in `data/sample/` (for testing code only).

Full beginner walkthrough: **[docs/01_STEP_BY_STEP_GUIDE.md](docs/01_STEP_BY_STEP_GUIDE.md)**

## 5. What one run produces

```
runs/2026-12-06_19-47-25/
  00_run_summary.md          overview + links + plots
  01_data_inspector.md       facts | decision | agent explanation
  02_strategy_advisor.md     z-score or FFT, per thread, and who decided
  03_signal_analyst.md       anomaly rates: chosen method vs the others
  04_decision_maker.md       state, P(unbalanced), severity
  05_action_officer.md       action taken
  MAINTENANCE_TICKET_*.md    only for WATCH / CRITICAL
  decision.json              what n8n receives
  features.csv               every window's numbers
  spectrum_comparison.png, zscore_timeline.png, states.png
```

A complete example (made with synthetic data) is in [examples/sample_run_3E](examples/sample_run_3E/00_run_summary.md).

## 6. Code map

| Module | What it does |
|---|---|
| `config.py` | every setting in one place |
| `main.py` | command line: check, run, batch, train-model, make-sample |
| `api.py` | Flask API that n8n calls |
| `src/data_loader.py` | read and check a CSV, profile it |
| `src/windowing.py` | 2-second windows + features per window |
| `src/fft_analysis.py` | the FFT (explained line by line in [docs/04_FFT_EXPLAINED.md](docs/04_FFT_EXPLAINED.md)) |
| `src/states.py` | KMeans speed states (low / medium / high) |
| `src/zscore_analysis.py` | state-aware and global z-scores |
| `src/strategy.py` | evidence for "z-score or FFT?" |
| `src/jev_client.py` | Jev decision model questions and answers |
| `src/severity_model.py` | Random Forest severity model |
| `src/agents.py` | the five crewAI agents |
| `src/actions.py` | NORMAL / WATCH / CRITICAL actions |
| `src/report_writer.py` | time-stamped run folder, one .md per agent |
| `src/plots.py` | report figures |
| `src/pipeline.py` | runs the five steps in order |
| `n8n/sensor_workflow.json` | n8n workflow to import |

Every module is described in [docs/08_MODULE_GUIDE.md](docs/08_MODULE_GUIDE.md).

## 7. Documentation

| Doc | For |
|---|---|
| [01 Step-by-step guide](docs/01_STEP_BY_STEP_GUIDE.md) | setting up and running everything |
| [02 Architecture](docs/02_ARCHITECTURE.md) | design and design choices |
| [03 Dataset](docs/03_DATASET.md) | dataset choice and justification |
| [04 FFT explained](docs/04_FFT_EXPLAINED.md) | line-by-line FFT explanation |
| [05 Z-score and states](docs/05_ZSCORE_AND_STATES_EXPLAINED.md) | z-score, speed states, why both matter |
| [06 Jev models](docs/06_JEV_MODELS.md) | how Jev models are used |
| [07 n8n setup](docs/07_N8N_SETUP.md) | automation |
| [08 Module guide](docs/08_MODULE_GUIDE.md) | every Python module described |
| [09 Requirements checklist](docs/09_REQUIREMENTS_CHECKLIST.md) | every brief requirement mapped to the code |
| [10 Viva preparation](docs/10_VIVA_PREP.md) | likely questions and answers |
| [11 Report template](docs/11_REPORT_TEMPLATE.md) | Moodle report skeleton |
| [12 Team plan](docs/12_TEAM_PLAN.md) | split of work for three members |
