"""
data_loader.py
==============
Purpose : Read one sensor CSV file from the dataset and check that it looks right.

Input   : path to a file such as data/raw/3E.csv
Output  : a pandas DataFrame with the columns Measured_RPM, Vibration_1,
          Vibration_2, Vibration_3, plus the true unbalance level taken from
          the file name (used only for evaluation, never for decisions).

Why it matters: every later step trusts this data, so problems (missing
columns, empty values) are caught here, early, with a clear message.
"""

from pathlib import Path
import re

import pandas as pd

import config


def unbalance_level_from_name(path):
    """
    Read the unbalance level from a file name.
    '3E.csv' -> 3. The dataset names files <digit><D or E>.csv where the digit
    is the unbalance strength (0 = none, 4 = strongest).
    Returns None if the name does not follow that pattern.
    """
    match = re.match(r"^(\d)[DE]", Path(path).name)   # first char a digit, then D or E
    return int(match.group(1)) if match else None


def load_sensor_file(path, max_seconds=None):
    """
    Load a dataset CSV, skip the motor start-up and optionally keep only the
    first `max_seconds` of data (useful on small laptops).
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Download the dataset from Kaggle and put the "
            f"CSV files in {config.DATA_DIR} (see docs/01_STEP_BY_STEP_GUIDE.md)."
        )

    fs = config.SAMPLING_RATE_HZ
    max_seconds = config.MAX_SECONDS if max_seconds is None else max_seconds

    # Number of rows to skip at the start (start-up) and to read in total.
    skip_rows = int(config.SKIP_SECONDS * fs)
    n_rows = int(max_seconds * fs) if max_seconds and max_seconds > 0 else None

    wanted = [config.RPM_COLUMN] + config.VIBRATION_COLUMNS
    # skiprows=range(1, skip_rows+1) keeps the header line (row 0) and drops the start-up rows.
    df = pd.read_csv(path, usecols=wanted, skiprows=range(1, skip_rows + 1), nrows=n_rows)

    # --- basic quality checks -------------------------------------------------
    missing = df.isna().sum().sum()
    if missing:
        df = df.dropna()          # very few rows; simplest safe choice is to drop them
    if len(df) < fs * config.WINDOW_SECONDS:
        raise ValueError(f"{path.name}: not enough data for even one analysis window.")

    df.attrs["file_name"] = path.name                      # remember where data came from
    df.attrs["true_level"] = unbalance_level_from_name(path)
    df.attrs["dropped_missing"] = int(missing)
    return df


def profile(df):
    """
    Plain-language facts about a loaded file, used by the Data Inspector agent.
    Returns a dictionary (easy to turn into JSON or Markdown).
    """
    fs = config.SAMPLING_RATE_HZ
    facts = {
        "file": df.attrs.get("file_name"),
        "rows": int(len(df)),
        "duration_seconds": round(len(df) / fs, 1),
        "sampling_rate_hz": fs,
        "rpm_min": round(float(df[config.RPM_COLUMN].min()), 1),
        "rpm_max": round(float(df[config.RPM_COLUMN].max()), 1),
        "rows_dropped_missing": df.attrs.get("dropped_missing", 0),
        "threads": {},
    }
    for col in config.VIBRATION_COLUMNS:
        s = df[col]
        facts["threads"][col] = {
            "mean": round(float(s.mean()), 5),
            "std": round(float(s.std()), 5),
            "min": round(float(s.min()), 5),
            "max": round(float(s.max()), 5),
        }
    return facts
