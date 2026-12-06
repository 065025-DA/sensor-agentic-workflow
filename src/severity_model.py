"""
severity_model.py
=================
Purpose : The "model development" part. A scikit-learn Random Forest learns to
          predict the unbalance level (0 = none ... 4 = severe) from the window
          features, using all five evaluation files 0E-4E.

Why a Random Forest?
    - works well on small tables of numeric features
    - needs no scaling
    - can say which features mattered most (feature_importances_), which keeps
      the model explainable

Why split in BLOCKS and not randomly?
    Neighbouring 2-second windows are almost identical. A random split would
    put near-copies in both train and test and give a falsely high score.
    A plain "first 70% / last 30%" split has the opposite problem: the motor
    speeds up during the recording, so the test part would contain only
    speeds the model never saw. So every file is cut into 30-second blocks
    (15 windows) and every third block is held out for testing. Train and
    test then cover all speeds, without near-copies across the split.

Run once:  python main.py train-model
Saves:     models/severity_model.joblib and models/severity_model_report.md
"""

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

import config

MODEL_PATH = config.MODELS_DIR / "severity_model.joblib"


def feature_columns():
    """Features the model uses: speed + loudness + FFT peaks of every thread."""
    cols = ["rpm_mean"]
    for c in config.VIBRATION_COLUMNS:
        cols += [f"{c}_rms", f"{c}_amp_1x", f"{c}_amp_2x"]
    return cols


def train(tables_by_level):
    """
    tables_by_level : {0: window_table_of_0E, 1: ..., 4: ...}
    Returns a dictionary with the metrics, and saves the model.
    """
    train_parts, test_parts = [], []
    for level, table in tables_by_level.items():
        t = table.copy()
        t["level"] = level
        block = t["window_id"] // 15            # 15 windows x 2 s = 30-second blocks
        is_test = (block % 3) == 2              # every third block -> test set
        train_parts.append(t[~is_test])
        test_parts.append(t[is_test])
    train_df, test_df = pd.concat(train_parts), pd.concat(test_parts)

    cols = feature_columns()
    model = RandomForestClassifier(n_estimators=200, max_depth=8, random_state=42)
    model.fit(train_df[cols], train_df["level"])
    pred = model.predict(test_df[cols])

    levels = sorted(tables_by_level)
    metrics = {
        "accuracy": round(float(accuracy_score(test_df["level"], pred)), 3),
        "confusion_matrix": confusion_matrix(test_df["level"], pred, labels=levels).tolist(),
        "report": classification_report(test_df["level"], pred, zero_division=0),
        "importances": sorted(
            zip(cols, [round(float(v), 3) for v in model.feature_importances_]),
            key=lambda kv: kv[1], reverse=True,
        ),
        "n_train": len(train_df),
        "n_test": len(test_df),
        "levels": levels,
    }
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    _write_report(metrics)
    return metrics


def _write_report(m):
    lines = [
        "# Severity model report (Random Forest)",
        "",
        f"- Training windows: {m['n_train']} (two of every three 30-second blocks)",
        f"- Test windows: {m['n_test']} (every third 30-second block)",
        f"- **Test accuracy: {m['accuracy']}**",
        "",
        "## Confusion matrix (rows = true level, columns = predicted level)",
        "",
        "| true \\ pred | " + " | ".join(str(l) for l in m["levels"]) + " |",
        "|---" * (len(m["levels"]) + 1) + "|",
    ]
    for lvl, row in zip(m["levels"], m["confusion_matrix"]):
        lines.append(f"| {lvl} | " + " | ".join(str(v) for v in row) + " |")
    lines += ["", "## Most important features", ""]
    lines += [f"- {name}: {imp}" for name, imp in m["importances"][:8]]
    lines += ["", "## Full classification report", "", "```", m["report"], "```"]
    (config.MODELS_DIR / "severity_model_report.md").write_text("\n".join(lines), encoding="utf-8")


def predict_levels(table):
    """Predicted level per window, or None if the model has not been trained yet."""
    if not MODEL_PATH.exists():
        return None
    model = joblib.load(MODEL_PATH)
    return model.predict(table[feature_columns()])
