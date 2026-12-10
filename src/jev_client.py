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

import math

import requests

import config


def ask(state, questions):
    """Return validated answers, or None when the request cannot be used."""
    answers, _ = ask_with_status(state, questions)
    return answers


def ask_with_status(state: str, questions: dict) -> tuple[dict | None, str | None]:
    """Return the answer mapping or a bounded failure category."""
    url = config.JEV_BASE_URL.rstrip("/") + "/v1/systemone"
    body = {"model": config.JEV_MODEL, "state": state, "questions": questions}
    headers = {"Authorization": f"Bearer {config.JEV_API_KEY}"}
    try:
        reply = requests.post(url, json=body, headers=headers, timeout=config.JEV_TIMEOUT_SECONDS)
        reply.raise_for_status()
    except requests.Timeout:
        return None, "timeout"
    except requests.HTTPError:
        return None, "http_error"
    except requests.RequestException:
        return None, "network_error"

    try:
        payload = reply.json()
        answers = payload.get("answers") if isinstance(payload, dict) else None
        if not isinstance(answers, dict):
            raise ValueError("Expected an answer mapping")
        for name, question in questions.items():
            _validate_answer(answers.get(name), question)
    except (TypeError, ValueError, OverflowError):
        return None, "invalid_response"
    return answers, None


def availability_status() -> tuple[dict | None, str | None]:
    return ask_with_status("The machine is running.", {
        "running": {"type": "noul", "instructions": "Is the machine running?"}
    })


def is_available():
    """Check whether Jev can answer a small typed question."""
    answers, _ = availability_status()
    return answers is not None


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError("Expected a number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Expected a finite number")
    return number


def _probability(value):
    number = _number(value)
    if not 0 <= number <= 1:
        raise ValueError("Expected a probability in [0, 1]")
    return number


def _validate_answer(answer, question):
    if not isinstance(answer, dict):
        raise ValueError("Expected an answer object")
    kind = question["type"]
    if kind == "noul":
        value = answer.get("noul", answer.get("probability"))
        if isinstance(value, dict):
            if "false" in value:
                _probability(value["false"])
            value = value.get("true")
        _probability(value)
        return

    probabilities = answer.get("probabilities", {})
    if not isinstance(probabilities, dict):
        raise ValueError("Expected a probability mapping")
    for probability in probabilities.values():
        _probability(probability)

    criteria = question.get("criteria")
    if kind == "choice":
        explicit = answer.get("choice")
        if explicit is not None and (not isinstance(explicit, str) or not explicit):
            raise ValueError("Expected a choice label")
        labels = [*probabilities]
        if explicit is not None:
            labels.append(explicit)
        if not labels or (criteria is not None and any(label not in criteria for label in labels)):
            raise ValueError("Expected an allowed choice label")
    elif kind == "score":
        explicit = answer.get("score")
        indices = [int(key) for key in probabilities]
        limit = len(criteria) if criteria is not None else len(SEVERITY_LEVELS)
        if any(not 0 <= index < limit for index in indices):
            raise ValueError("Expected an allowed score level")
        if explicit is not None:
            score = _number(explicit)
            if not 0 <= score <= limit - 1:
                raise ValueError("Expected a score within the rubric")
            if score != int(score):
                # System One returns the probability-weighted level, not an integer.
                # Require a supporting distribution for fractional scores.
                weights = {int(k): _probability(v) for k, v in probabilities.items()}
                if (not weights or len(weights) != len(probabilities)
                        or not math.isclose(sum(weights.values()), 1.0, abs_tol=1e-5)
                        or not math.isclose(score, sum(k * v for k, v in weights.items()), abs_tol=1e-5)):
                    raise ValueError("Fractional score requires a consistent probability distribution")
        elif not indices:
            raise ValueError("Missing score or probability distribution")
    else:
        raise ValueError("Unknown answer type")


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
