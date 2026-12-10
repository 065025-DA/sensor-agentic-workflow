"""
config.py
=========
One place for every setting in the project.

Why a separate config file?
    If a number (like the window length or the z-score threshold) is written
    inside many modules, changing it means hunting through the code. Keeping
    all settings here means the whole team changes them in ONE place, and the
    examiner can see every assumption the project makes at a glance.

Values can be overridden with environment variables (see .env.example), so the
same code runs on every team member's laptop without editing this file.
"""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent          # folder that holds this file

# Read optional settings from a .env file (KEY=value per line) without any
# extra library. Variables already set in the terminal win over the file.
_env_file = PROJECT_ROOT / ".env"
if _env_file.exists():
    for _line in _env_file.read_text().splitlines():
        if "=" in _line and not _line.strip().startswith("#"):
            _key, _value = _line.split("=", 1)
            os.environ.setdefault(_key.strip(), _value.strip())

# ---------------------------------------------------------------------------
# Folders
# ---------------------------------------------------------------------------
DATA_DIR = PROJECT_ROOT / os.getenv("DATA_DIR", "data/raw")   # real Kaggle CSVs go here (relative to project)
SAMPLE_DIR = PROJECT_ROOT / "data" / "sample"           # small synthetic files for testing
RUNS_DIR = PROJECT_ROOT / "runs"                        # one time-stamped folder per run
MODELS_DIR = PROJECT_ROOT / "models"                    # used only by the reference Python engine
ACTIONS_LOG = PROJECT_ROOT / "runs" / "actions_log.csv" # every action ever taken

# ---------------------------------------------------------------------------
# Dataset facts (Fraunhofer "Vibration Analysis on Rotating Shaft")
# ---------------------------------------------------------------------------
SAMPLING_RATE_HZ = 4096          # the sensors record 4096 values per second
RPM_COLUMN = "Measured_RPM"      # rotation speed of the motor
VIBRATION_COLUMNS = ["Vibration_1", "Vibration_2", "Vibration_3"]   # the three sensor "threads"
BASELINE_FILE = os.getenv("BASELINE_FILE", "0E.csv")   # 0 = no unbalance = healthy reference

# Unbalance strength of each file, from the dataset documentation
# (digit in the file name: 0 = none ... 4 = strongest).
UNBALANCE_LEVELS = {0: "none", 1: "slight", 2: "moderate", 3: "high", 4: "severe"}

# ---------------------------------------------------------------------------
# Signal-processing settings
# ---------------------------------------------------------------------------
WINDOW_SECONDS = float(os.getenv("WINDOW_SECONDS", 2.0))  # length of each analysis window
SKIP_SECONDS = float(os.getenv("SKIP_SECONDS", 10.0))     # ignore motor start-up at the beginning
MAX_SECONDS = float(os.getenv("MAX_SECONDS", 0))          # 0 = read whole file; e.g. 300 = first 5 min
N_SPEED_STATES = int(os.getenv("N_SPEED_STATES", 3))     # 3 = low / medium / high speed

# ---------------------------------------------------------------------------
# Decision thresholds
# ---------------------------------------------------------------------------
Z_THRESHOLD = float(os.getenv("Z_THRESHOLD", 3.0))   # |z| above this = unusual window
# Strategy rule (used to decide z-score vs FFT for each thread):
PERIODICITY_THRESHOLD = 0.20   # share of signal energy at the rotation frequency
SPEED_DEPENDENCE_THRESHOLD = 0.50  # |correlation| between vibration level and RPM

# Action thresholds on the probability that the shaft is unbalanced
WATCH_PROBABILITY = 0.30
CRITICAL_PROBABILITY = 0.70

# ---------------------------------------------------------------------------
# KNIME (the data-processing and model-development engine)
# ---------------------------------------------------------------------------
# Folder shared by Python and KNIME. Python writes control.csv and copies the
# data here; KNIME reads them and writes its results here. In KNIME, every
# CSV Reader / CSV Writer points to a file in this folder.
KNIME_IO_DIR = PROJECT_ROOT / os.getenv("KNIME_IO_DIR", "knime_io")

# How Python starts KNIME:
#   batch    = run the workflow headless from the command line (fully automatic)
#   manual   = you click "Execute all" in KNIME; Python waits until the new output files appear
#   simulate = TESTING ONLY: a Python stand-in produces KNIME-shaped files
KNIME_MODE = os.getenv("KNIME_MODE", "batch")

# Path to the KNIME program, e.g.
#   Windows: C:\Program Files\KNIME\knime.exe
#   Mac:     /Applications/KNIME.app/Contents/MacOS/knime
KNIME_EXECUTABLE = os.getenv("KNIME_EXECUTABLE", r"C:\Program Files\KNIME\knime.exe")

# Folder in your KNIME workspace that holds the three workflows, e.g.
#   C:\Users\<you>\knime-workspace\sensor_project
KNIME_WORKFLOWS_DIR = Path(os.getenv("KNIME_WORKFLOWS_DIR", Path.home() / "knime-workspace" / "sensor_project"))
KNIME_TIMEOUT_SECONDS = int(os.getenv("KNIME_TIMEOUT_SECONDS", 1800))

# Small files shared through GitHub: Divisha's real feature tables and model,
# so the 8 GB laptops never have to process the raw 7-million-row CSVs.
SHARED_DIR = PROJECT_ROOT / "shared"

WORKFLOW_FEATURES = "01_feature_engine"     # windows + RMS + FFT features
WORKFLOW_ANALYSIS = "02_analysis_engine"    # states, z-scores, flags, severity prediction
WORKFLOW_TRAINING = "03_model_training"     # Random Forest severity model

# ---------------------------------------------------------------------------
# AI models
# ---------------------------------------------------------------------------
# Text LLM that powers the crewAI agents (they WRITE and EXPLAIN).
CREW_LLM_MODEL = os.getenv("CREW_LLM_MODEL", "ollama/llama3.2")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

# Jev-style decision model (it DECIDES, returning probabilities).
# Default: open-source decision model served by Ollama (>= 0.35).
JEV_BASE_URL = os.getenv("JEV_BASE_URL", OLLAMA_URL)   # or https://api.typesafe.ai for hosted Jev
JEV_MODEL = os.getenv("JEV_MODEL", "nimble")             # or tev1:0.8b on a small laptop
JEV_API_KEY = os.getenv("JEV_API_KEY", "ollama")
JEV_TIMEOUT_SECONDS = 60
