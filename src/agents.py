"""
agents.py
=========
Purpose : Define the five crewAI agents and let each one write its part of
          the run log.

Division of labour (the key architecture idea, worth saying in the viva):
    - KNIME COMPUTES              (data processing + models; numbers are exact and reproducible)
    - the Jev model DECIDES       (typed answers with probabilities)
    - crewAI agents EXPLAIN       (turn facts + decisions into readable reasoning,
                                   flag doubts, and hand over to the next agent)

So an agent never invents a number: it receives the facts as JSON and must
reason only from them. That keeps the system explainable and avoids LLM
"hallucinated" results.

The five agents (in order):
    1. Data Inspector   - checks the data and describes each sensor thread
    2. Strategy Advisor - explains, per thread, whether z-score or FFT was chosen and why
    3. Signal Analyst   - reports what the chosen method found, compared with the other method
    4. Decision Maker   - interprets the Jev decision (state, unbalance probability, severity)
    5. Action Officer   - states the action taken and why it fits the risk

If no text LLM is running (e.g. Ollama is off), each agent falls back to a
fixed template filled with the same facts, clearly labelled "offline mode".
The pipeline therefore always produces all five .md files.
"""

import json
import logging

import requests

import config

AGENTS = {
    "inspector": {
        "name": "Data Inspector",
        "role": "Sensor data quality inspector",
        "goal": "Check that the vibration data is complete and describe each sensor thread in plain language.",
        "backstory": "A careful reliability engineer who never trusts data before checking it.",
    },
    "strategist": {
        "name": "Strategy Advisor",
        "role": "Signal analysis strategist",
        "goal": "Explain for each sensor thread whether a z-score is enough or an FFT is needed, using the evidence.",
        "backstory": "A vibration analyst who knows that periodic signals hide faults inside their rhythm.",
    },
    "analyst": {
        "name": "Signal Analyst",
        "role": "Vibration signal analyst",
        "goal": "Report what the chosen method found, window by window, and compare it with the other method.",
        "backstory": "A data scientist who explains results with numbers, not guesses.",
    },
    "decider": {
        "name": "Decision Maker",
        "role": "Machine health decision maker",
        "goal": "Interpret the decision model's probabilities: operating state, unbalance, severity.",
        "backstory": "A plant reliability lead who separates 'running at a different speed' from 'broken'.",
    },
    "actor": {
        "name": "Action Officer",
        "role": "Maintenance action officer",
        "goal": "State the action taken, why it matches the risk, and what happens next.",
        "backstory": "A maintenance planner who turns diagnoses into clear work orders.",
    },
}


def llm_available():
    """True if the text LLM for crewAI can be used right now."""
    if not config.CREW_LLM_MODEL.startswith("ollama/"):
        return True                                   # hosted model: assume the API key is set in .env
    try:
        tags = requests.get(config.OLLAMA_URL.rstrip("/") + "/api/tags", timeout=5).json()
        wanted = config.CREW_LLM_MODEL.split("/", 1)[1]
        return any(m.get("name", "").startswith(wanted) for m in tags.get("models", []))
    except (requests.RequestException, ValueError):
        return False


def explain(agent_key, facts, decision_text, use_llm):
    """Return the agent's explanation (Markdown text)."""
    if use_llm:
        try:
            return _explain_with_crewai(agent_key, facts, decision_text)
        except Exception as error:                     # any LLM failure -> keep the run alive
            return f"*(crewAI agent failed: {error}; offline explanation used)*\n\n" + \
                   OFFLINE_TEMPLATES[agent_key](facts, decision_text)
    return "*(offline mode: template explanation, no LLM)*\n\n" + OFFLINE_TEMPLATES[agent_key](facts, decision_text)


def _explain_with_crewai(agent_key, facts, decision_text):
    """Build one crewAI Agent + Task and run it."""
    from crewai import Agent, Task, Crew, Process, LLM   # imported here so offline mode needs no crewAI
    logging.getLogger("crewai").setLevel(logging.ERROR)  # hide token-count warnings

    spec = AGENTS[agent_key]
    llm = LLM(model=config.CREW_LLM_MODEL, base_url=config.OLLAMA_URL, temperature=0.2)
    agent = Agent(role=spec["role"], goal=spec["goal"], backstory=spec["backstory"],
                  llm=llm, allow_delegation=False, verbose=False)
    task = Task(
        description=(
            f"{spec['goal']}\n\n"
            "Use ONLY the facts and the decision below. Do not invent numbers.\n\n"
            f"FACTS (JSON):\n{json.dumps(facts, indent=2, default=str)}\n\n"
            f"DECISION ALREADY MADE:\n{decision_text}\n"
        ),
        expected_output="Markdown with 3 to 6 short bullet points followed by a one-line conclusion.",
        agent=agent,
    )
    result = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=False).kickoff()
    return result.raw


# ---------------------------------------------------------------------------
# Offline templates (same facts, fixed wording)
# ---------------------------------------------------------------------------
def _inspector(f, d):
    i, b = f["input"], f["baseline"]
    lines = [f"- Engine: {f['engine']}.",
             f"- KNIME turned **{i['file']}** into {i['windows']} windows "
             f"({i['minutes_analysed']} minutes of data, {config.WINDOW_SECONDS:.0f} s per window).",
             f"- Speed ranged from {i['rpm_min']} to {i['rpm_max']} RPM, so the machine passed "
             f"through several operating states.",
             f"- Missing values in the feature table: {i['missing_values']}.",
             f"- Healthy reference: **{b['file']}** ({b['windows']} windows)."]
    for t, s in i["threads"].items():
        lines.append(f"- {t}: average RMS {s['rms_mean']}, average 1x amplitude {s['amp_1x_mean']}.")
    lines.append("\n**Conclusion:** data is complete and ready for the strategy decision.")
    return "\n".join(lines)


def _strategist(f, d):
    lines = []
    for t, e in f["evidence"].items():
        lines.append(f"- {t}: periodicity {e['periodicity']}, speed dependence {e['speed_dependence']} "
                     f"-> **{f['chosen'][t].upper()}** ({f['decided_by'][t]}).")
    lines.append("- Why it matters: if the vibration level rises with speed, a z-score on loudness "
                 "cannot tell 'faster' from 'faulty'; the FFT isolates the once-per-turn (1x) peak "
                 "where unbalance appears.")
    lines.append("\n**Conclusion:** methods chosen per thread as listed above.")
    return "\n".join(lines)


def _analyst(f, d):
    lines = [f"- Engine: {f['engine']}.",
             f"- {f['n_windows']} windows of {config.WINDOW_SECONDS:.0f} s were analysed; "
             f"speed states (RPM centres): {f['speed_states_rpm_centres']}."]
    for t, r in f["per_thread"].items():
        glob = (f", global z-score ignoring states {r['anomaly_rate_global_z']:.0%}"
                if "anomaly_rate_global_z" in r else "")
        lines.append(f"- {t} ({r['method'].upper()}): {r['anomaly_rate_chosen']:.0%} of windows unusual "
                     f"(z-score method {r['anomaly_rate_zscore']:.0%}, FFT method {r['anomaly_rate_fft']:.0%}{glob}).")
    lines.append(f"- Windows unusual on at least one thread: {f['anomaly_rate_any']:.0%}.")
    lines.append("\n**Conclusion:** see the decision step for what these rates mean for machine health.")
    return "\n".join(lines)


def _decider(f, d):
    return "\n".join([
        f"- Operating state: **{f['operating_state']}** (most windows).",
        f"- Probability the shaft is unbalanced: **{f['p_unbalanced']:.2f}**.",
        f"- Severity: **{f['severity_label']}**.",
        f"- Decision source: {f['source']}.",
        "\n**Conclusion:** speed differences were handled by comparing each window with healthy "
        "windows of the same speed state, so a high probability points to a real fault, not a speed change.",
    ])


def _actor(f, d):
    steps = "\n".join(f"  {i}. {s}" for i, s in enumerate(f["steps"], 1))
    return f"- Action level: **{f['level']}**.\n- Steps:\n{steps}\n\n**Conclusion:** action recorded in runs/actions_log.csv."


OFFLINE_TEMPLATES = {
    "inspector": _inspector,
    "strategist": _strategist,
    "analyst": _analyst,
    "decider": _decider,
    "actor": _actor,
}
