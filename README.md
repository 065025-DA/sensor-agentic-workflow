# Agentic Sensor-Data Workflow with KNIME: rotating shaft unbalance detection

An agentic workflow in which **crewAI agents examine sensor data, decide how it should be analysed (z-score or FFT), steer KNIME to do that analysis and build the model, decide what the result means, and act on it**. n8n automates the whole run, and every agent writes its reasoning to a Markdown file in a time-stamped folder.

| Part of the brief | Tool used |
|---|---|
| data-processing and model-development engine | **KNIME Analytics Platform** (3 workflows) |
| agents | **crewAI** |
| automation | **n8n** |
| decisions with probabilities | **Jev-style decision model** (Ollama) |

> Group project, Agentic AI / Sensor Data. Group of three.

---

## 1. The problem in one paragraph

A motor drives a shaft. If the shaft carries extra weight on one side (an **unbalance**), it wobbles once per turn, which wears out bearings and eventually breaks the machine. Three vibration sensors (three **threads** of data) record the shaft at 4096 readings per second while the speed changes between about 1060 and 1900 RPM. The challenge is the one the professor described: a healthy shaft at high speed vibrates more than a healthy shaft at low speed. **Different speed is a different state, not a fault.** The system must tell "running faster" apart from "unbalanced".

## 2. Architecture

```mermaid
flowchart TD
    N8N["n8n: manual or hourly trigger"] -->|POST /run| API["api.py (Flask)"]
    API --> A1
    subgraph Agents["crewAI agents (Python)"]
      A1["1. Data Inspector"] --> A2["2. Strategy Advisor<br/>Jev decides z-score or FFT per thread<br/>writes control.csv"]
      A2 --> A3["3. Signal Analyst"]
      A3 --> A4["4. Decision Maker<br/>Jev: state, P(unbalanced), severity"]
      A4 --> A5["5. Action Officer<br/>NORMAL / WATCH / CRITICAL"]
    end
    subgraph KNIME["KNIME engine (batch mode)"]
      K1["01_feature_engine<br/>windows, RMS (GroupBy), FFT (Python Script node)"]
      K2["02_analysis_engine<br/>k-Means states, z-scores per state,<br/>Rule Engine flags using control.csv,<br/>Random Forest prediction"]
      K3["03_model_training<br/>Random Forest Learner / Scorer"]
    end
    A1 -->|runs| K1
    K1 -->|features| A1
    A2 -->|control.csv| K2
    A3 -->|runs| K2
    K2 -->|window_results| A3
    K3 -.->|model| K2
    A5 -->|decision JSON| N8N2["n8n IF nodes: alert / notice / log"]
    Agents -.->|one .md per agent| RUN["runs/YYYY-MM-DD_HH-MM-SS/"]
```

**Who does what**

| Layer | Tool | Job |
|---|---|---|
| Compute | **KNIME** | read, filter, window, RMS, FFT, k-Means states, z-scores, flags, Random Forest |
| Decide | Jev-style decision model (`nimble` / `tev1` in Ollama) | typed answers with probabilities: "z-score or FFT?", "unbalanced?", "how severe?" |
| Explain and steer | crewAI agents | examine KNIME's output, write `control.csv` to guide KNIME, explain every step in a .md file |
| Automate | n8n | starts runs, routes the result to an alert, notice or log |

**How the agents guide KNIME:** the Strategy Advisor writes its decision (z-score or FFT per sensor thread) into `knime_io/control.csv`. KNIME reads it (Table Row to Variable), and its Rule Engine nodes flag windows with the chosen method. Python starts KNIME headless (batch mode) and waits for its output files.

Details: [docs/02_ARCHITECTURE.md](docs/02_ARCHITECTURE.md)

## 3. Dataset

**Vibration Analysis on Rotating Shaft** (Fraunhofer IIS/EAS, CC BY 4.0)
- Kaggle: https://www.kaggle.com/datasets/jishnukoliyadan/vibration-analysis-on-rotating-shaft
- Original: https://fordatis.fraunhofer.de/handle/fordatis/151

Five evaluation files, `0E.csv` (no unbalance) to `4E.csv` (strongest), each about 28 minutes at 4096 Hz with columns `V_in, Measured_RPM, Vibration_1, Vibration_2, Vibration_3`. Why this dataset: [docs/03_DATASET.md](docs/03_DATASET.md)

## 4. Quick start

1. Install Python 3.11, KNIME 5.x (with the KNIME Python Integration extension), Ollama and Node.js.
2. Clone and install:
   ```bash
   git clone https://github.com/065025-DA/sensor-agentic-workflow.git
   cd sensor-agentic-workflow
   python -m venv .venv
   # Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Put `0E.csv` ... `4E.csv` in `data/raw/`.
4. Build the three KNIME workflows: **[docs/13_KNIME_BUILD_GUIDE.md](docs/13_KNIME_BUILD_GUIDE.md)**.
5. Copy `.env.example` to `.env` and set `KNIME_EXECUTABLE` and `KNIME_WORKFLOWS_DIR`.
6. Run:
   ```bash
   ollama pull llama3.2 && ollama pull nimble
   python main.py check
   python main.py train-model                    # KNIME builds the Random Forest
   python main.py run --input data/raw/3E.csv    # one full agentic run
   python main.py batch                          # all five files + truth comparison
   ```

**Team guide (start here): [docs/Team_Guide.pdf](docs/Team_Guide.pdf)**: every member's tasks step by step, including the mandatory Superpowers workflow.

Full beginner walkthrough: **[docs/01_STEP_BY_STEP_GUIDE.md](docs/01_STEP_BY_STEP_GUIDE.md)**

## 5. What one run produces

```
runs/2026-12-07_10-15-02/
  00_run_summary.md          overview + links + plots
  01_data_inspector.md       facts | decision | agent explanation
  02_strategy_advisor.md     z-score or FFT per thread, who decided, control.csv sent to KNIME
  03_signal_analyst.md       KNIME's anomaly rates: chosen method vs the other
  04_decision_maker.md       state, P(unbalanced), severity
  05_action_officer.md       action taken
  MAINTENANCE_TICKET_*.md    only for WATCH / CRITICAL
  control.csv                the instructions KNIME received
  window_results.csv         KNIME's per-window results
  decision.json              what n8n receives
  zscore_timeline.png, states.png
```

An example of the format is in [examples/sample_run_3E](examples/sample_run_3E/00_run_summary.md) (made with synthetic data and the KNIME simulator, for illustration only).

## 6. Code and workflow map

| Item | What it does |
|---|---|
| `knime/workflows/*.knwf` | the three exported KNIME workflows (added after building) |
| `knime/scripts/window_features.py` | FFT code inside KNIME's Python Script node, explained line by line in [docs/04](docs/04_FFT_EXPLAINED.md) |
| `shared/` | small real-data outputs from the college computer (features, model), so 8 GB laptops skip the raw data |
| `config.py` | every setting in one place |
| `main.py` | command line: check, train-model, run, batch, make-sample |
| `api.py` | Flask API that n8n calls |
| `src/knime_runner.py` | copies inputs, writes `control.csv`, runs KNIME (batch / manual), reads outputs |
| `src/strategy.py` | evidence for "z-score or FFT?" |
| `src/jev_client.py` | Jev decision model questions and answers |
| `src/agents.py` | the five crewAI agents |
| `src/actions.py` | NORMAL / WATCH / CRITICAL actions |
| `src/report_writer.py` | time-stamped run folder, one .md per agent |
| `src/plots.py` | report figures from KNIME's results |
| `src/pipeline.py` | runs the five steps in order |
| `n8n/sensor_workflow.json` | n8n workflow (built by Sana, exported here) |
| `reference_python/`, `tests/` | testing only: a Python copy of the KNIME logic, used to test the agents without KNIME |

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
| [08 Module guide](docs/08_MODULE_GUIDE.md) | every module and KNIME workflow described |
| [09 Requirements checklist](docs/09_REQUIREMENTS_CHECKLIST.md) | every brief requirement mapped to evidence |
| [10 Viva preparation](docs/10_VIVA_PREP.md) | likely questions and answers |
| [11 Report template](docs/11_REPORT_TEMPLATE.md) | Moodle report skeleton |
| [12 Team plan](docs/12_TEAM_PLAN.md) | Divisha / Archit / Sana: tasks, branches, timeline |
| [13 KNIME build guide](docs/13_KNIME_BUILD_GUIDE.md) | node-by-node instructions for the three workflows |
