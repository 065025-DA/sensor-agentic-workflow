"""
jev_client.py
=============
Purpose : Talk to a Jev-style DECISION model.

What is a Jev model? (from the brief)
    It does not write text. It receives a "state" (some context) plus typed
    questions, and returns calibrated probabilities for every answer in one
    parallel pass. That makes it the right tool for the yes/no and
    which-one decisions in this workflow, while the crewAI agents (text LLMs)
    do the explaining.

Where it is used in this project:
    1. Strategy  : for each thread, "z-score or FFT?"           (choice)
    2. Decision  : "Which speed state?"                          (choice)
                   "Is the shaft unbalanced?"                    (noul = yes/no probability)
                   "How severe?"                                 (score, 5 levels)

How it is reached:
    Open-source Jev-style models (e.g. `nimble`, `tev1:0.8b`) run locally in
    Ollama 0.35+ on the endpoint POST {JEV_BASE_URL}/v1/systemone.
    The hosted TypeSafe Jev API uses the same request shape.

Request body:   {"model": ..., "state": "...", "questions": {name: {type, instructions, criteria}}}
Response body:  {"answers": {name: {...probabilities...}}, "usage": {...}}

If the model is not running, ask() returns None and the caller uses a clearly
labelled rule-based fallback, so the pipeline never breaks during a demo.
"""

import requests

import config


def ask(state, questions):
    """
    Send one state + several questions. Returns the 'answers' dictionary,
    or None if the decision model could not be reached.
    """
    url = config.JEV_BASE_URL.rstrip("/") + "/v1/systemone"
    body = {"model": config.JEV_MODEL, "state": state, "questions": questions}
    headers = {"Authorization": f"Bearer {config.JEV_API_KEY}"}
    try:
        reply = requests.post(url, json=body, headers=headers, timeout=config.JEV_TIMEOUT_SECONDS)
        reply.raise_for_status()
        return reply.json().get("answers")
    except (requests.RequestException, ValueError):
        return None


def is_available():
    """Quick check used at the start of a run (printed in the run summary)."""
    return ask("The machine is running.", {
        "running": {"type": "noul", "instructions": "Is the machine running?"}
    }) is not None


# ---------------------------------------------------------------------------
# Helpers that read the answer shapes safely
# ---------------------------------------------------------------------------
def read_choice(answer):
    """-> (chosen_label, {label: probability})"""
    probs = {str(k): float(v) for k, v in (answer.get("probabilities") or {}).items()}
    chosen = answer.get("choice") or (max(probs, key=probs.get) if probs else None)
    return chosen, probs


def read_noul(answer):
    """-> probability that the answer is TRUE (0..1)"""
    value = answer.get("noul", answer.get("probability"))
    if isinstance(value, dict):                       # some servers return {"true": p, "false": q}
        value = value.get("true")
    return float(value)


def read_score(answer):
    """-> (score_index, {index: probability})"""
    probs = {int(k): float(v) for k, v in (answer.get("probabilities") or {}).items()}
    score = answer.get("score")
    if score is None and probs:
        score = max(probs, key=probs.get)
    return int(round(float(score))), probs


# ---------------------------------------------------------------------------
# The questions this project asks
# ---------------------------------------------------------------------------
def strategy_question():
    return {
        "method": {
            "type": "choice",
            "instructions": "Which analysis method should be used to detect a fault in this sensor thread?",
            "criteria": {
                "zscore": "Signal behaves like noise around a stable level that does not depend on speed; "
                          "a fault would simply make it louder, so a z-score on overall level is enough.",
                "fft": "Signal is periodic (energy at the rotation frequency) or its level depends on speed; "
                       "a fault hides inside the repeating pattern, so frequency analysis (FFT) is needed.",
            },
        }
    }


SEVERITY_LEVELS = ["none", "slight", "moderate", "high", "severe"]


def health_questions(state_names):
    """state_names: the speed states found by KNIME k-Means, e.g. ['low_speed', 'medium_speed', 'high_speed']."""
    return {
        "operating_state": {
            "type": "choice",
            "instructions": "Which operating state is the machine mostly in?",
            "criteria": {name: f"Most windows are in the {name.replace('_', ' ')} state." for name in state_names},
        },
        "unbalanced": {
            "type": "noul",
            "instructions": "Is the rotating shaft unbalanced (a real fault, not just a different speed)?",
            "criteria": {
                "true": "Vibration at the rotation frequency is clearly above the healthy level for the same speed state.",
                "false": "Vibration is within the healthy range for its speed state; differences are explained by speed.",
            },
        },
        "severity": {
            "type": "score",
            "instructions": "How severe is the unbalance?",
            "criteria": [
                "none: matches the healthy baseline",
                "slight: small rise at the rotation frequency",
                "moderate: clear rise in many windows",
                "high: large rise in most windows",
                "severe: very large rise in almost all windows",
            ],
        },
    }
