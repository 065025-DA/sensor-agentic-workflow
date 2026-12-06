# 06. Jev models in this architecture

The brief: *"In your architecture, see if you can use Jev-models."* They are used at **two decision points**.

## 6.1 What a Jev model is

Jev was released by TypeSafe AI on **15 September 2026** (the brief's "2006" is a typo). It is a *decision model*: it does not generate text. It takes

- a **state**: any context, as text or JSON, and
- **typed questions**: `noul` (yes/no probability), `choice` (pick one label), `score` (a level on an ordered scale),

and returns a calibrated probability for each possible answer, for all questions in one parallel pass.

The original Jev is hosted by TypeSafe and closed. Ollama (version 0.35 and later) serves **open-source Jev-style decision models** on the same API at `POST /v1/systemone`: `nimble` (9B, from Bespoke Labs) and `tev1` / `tev1:0.8b` (from Together AI). This project uses those by default, so it costs nothing and runs offline.

## 6.2 Where Jev decides

| Step | State given to Jev | Question | Type | Used for |
|---|---|---|---|---|
| 2. Strategy | evidence text for one thread (periodicity, speed dependence, from KNIME features) | `method`: zscore or fft | choice | written to `control.csv`; KNIME's Rule Engine applies it |
| 4. Decision | KNIME's anomaly rates per thread, state counts, KNIME Random Forest level | `operating_state` | choice | report the state separately from health |
| 4. Decision | same | `unbalanced` | noul | P(unbalanced), drives the action thresholds |
| 4. Decision | same | `severity`: none / slight / moderate / high / severe | score | WATCH vs CRITICAL |

## 6.3 Why Jev rather than the text LLM for these steps

- The answers must be one of a fixed set. Jev cannot return an invalid label; a text LLM can.
- Jev returns **probabilities**, and the action rules are thresholds on a probability (0.30 and 0.70). A text answer has no calibrated confidence.
- It is fast: one call answers all three health questions together.
- The text LLM still has a job: the crewAI agents explain the decisions in the .md files.

## 6.4 The request and response (from `src/jev_client.py`)

Request:

```json
{
  "model": "nimble",
  "state": "Rotating shaft vibration analysis over 840 windows ...",
  "questions": {
    "unbalanced": {
      "type": "noul",
      "instructions": "Is the rotating shaft unbalanced (a real fault, not just a different speed)?",
      "criteria": {"true": "...", "false": "..."}
    },
    "severity": {
      "type": "score",
      "instructions": "How severe is the unbalance?",
      "criteria": ["none: ...", "slight: ...", "moderate: ...", "high: ...", "severe: ..."]
    }
  }
}
```

Response (shape):

```json
{
  "answers": {
    "unbalanced": {"type": "noul", "noul": 0.91},
    "severity":   {"type": "score", "score": 3, "confidence": 0.6, "probabilities": {"2": 0.3, "3": 0.6, "4": 0.1}}
  },
  "usage": {"input_tokens": 420, "output_tokens": 12}
}
```

## 6.5 Switching to the hosted Jev

In `.env`:

```
JEV_BASE_URL=https://api.typesafe.ai
JEV_MODEL=jev-latest
JEV_API_KEY=<key from TypeSafe>
```

## 6.6 If no decision model is running

`jev_client.ask()` returns `None` and the documented rule fallback decides (see `02_ARCHITECTURE.md` section 2.6). The .md file states "decided by rule fallback", so the reader always knows the source.
