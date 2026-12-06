"""
pipeline.py
===========
Purpose : The conductor. Runs the five agent steps in order and passes each
          step's results to the next one.

    Sensor CSV
       |
    [1] Data Inspector   load + check + profile                  -> 01_data_inspector.md
       |
    [2] Strategy Advisor windows, speed states, evidence,
                         Jev decides z-score vs FFT per thread    -> 02_strategy_advisor.md
       |
    [3] Signal Analyst   run the chosen method (and the other one
                         for comparison) against the healthy
                         baseline of the SAME speed state         -> 03_signal_analyst.md
       |
    [4] Decision Maker   Jev: operating state, P(unbalanced),
                         severity                                 -> 04_decision_maker.md
       |
    [5] Action Officer   choose + execute action (ticket, log,
                         JSON for n8n)                            -> 05_action_officer.md
       |
    00_run_summary.md + decision.json + features.csv + plots

Each step is a small function so it can be explained on its own.
"""

import json
from collections import Counter

import numpy as np

import config
from src import actions, agents, jev_client, plots, report_writer, severity_model, strategy
from src.data_loader import load_sensor_file, profile
from src.states import SpeedStateModel
from src.windowing import build_window_table
from src.zscore_analysis import fit_baseline_stats, flag_anomalies, zscores


def run(input_path, baseline_path=None, use_llm=None, use_jev=None, max_seconds=None):
    """Run the whole workflow on one input file. Returns the final decision dict."""
    baseline_path = baseline_path or (config.DATA_DIR / config.BASELINE_FILE)
    # Load first, so a missing file fails before an empty run folder is created.
    baseline_df = load_sensor_file(baseline_path, max_seconds)
    input_df = load_sensor_file(input_path, max_seconds)
    run_dir = report_writer.create_run_dir()

    # Decide automatically which AI services are usable (can be forced on/off).
    use_llm = agents.llm_available() if use_llm is None else use_llm
    use_jev = jev_client.is_available() if use_jev is None else use_jev
    print(f"[run] folder: {run_dir}")
    print(f"[run] crewAI LLM: {'ON' if use_llm else 'OFF (offline templates)'}; "
          f"Jev decision model: {'ON' if use_jev else 'OFF (rule fallback)'}")

    # ---------------- Step 1: Data Inspector ----------------
    facts1 = {"input": profile(input_df), "baseline": profile(baseline_df)}
    _write(run_dir, 1, "inspector", facts1,
           "Data accepted for analysis (no blocking quality problems).", use_llm)

    # ---------------- Step 2: Strategy Advisor ----------------
    baseline_table = build_window_table(baseline_df)
    input_table = build_window_table(input_df)
    state_model = SpeedStateModel().fit(baseline_table)
    baseline_table = state_model.label(baseline_table)
    input_table = state_model.label(input_table)

    evidence = strategy.thread_evidence(baseline_table)
    chosen, decided_by, decision_lines = {}, {}, []
    for thread, ev in evidence.items():
        method, source, probs = _choose_method(thread, ev, use_jev)
        chosen[thread] = method
        decided_by[thread] = source
        decision_lines.append(f"- **{thread} -> {method.upper()}** (decided by {source}"
                              + (f"; probabilities {probs}" if probs else "") + ")")
    facts2 = {"speed_states_rpm_centres": state_model.centres_rpm, "evidence": evidence, "chosen": chosen,
              "decided_by": decided_by}
    _write(run_dir, 2, "strategist", facts2, "\n".join(decision_lines), use_llm)

    # ---------------- Step 3: Signal Analyst ----------------
    facts3 = _analyse(baseline_table, input_table, chosen)
    input_table.to_csv(run_dir / "features.csv", index=False)
    first = config.VIBRATION_COLUMNS[0]
    plots.spectrum_comparison(baseline_df, input_df, baseline_table, input_table, first, run_dir)
    plots.zscore_timeline(input_table, first, run_dir)
    plots.states_plot(input_table, run_dir)
    _write(run_dir, 3, "analyst", facts3,
           "Anomaly rates computed with the method chosen for each thread "
           "(the other methods are shown only for comparison).", use_llm)

    # ---------------- Step 4: Decision Maker ----------------
    facts4 = _decide(input_table, facts3, chosen, use_jev)
    _write(run_dir, 4, "decider", facts4,
           f"Operating state **{facts4['operating_state']}**, P(unbalanced) = "
           f"**{facts4['p_unbalanced']:.2f}**, severity **{facts4['severity_label']}** "
           f"(source: {facts4['source']}).", use_llm)

    # ---------------- Step 5: Action Officer ----------------
    action = actions.choose_action(facts4["p_unbalanced"], facts4["severity_index"], facts4["operating_state"])
    context = {"file": facts1["input"]["file"], **facts4}
    action = actions.execute(action, run_dir, context)
    facts5 = {**action}
    _write(run_dir, 5, "actor", facts5, f"Action level **{action['level']}** executed.", use_llm)

    # ---------------- Summary ----------------
    result = {
        "run_folder": run_dir.name,
        "file": facts1["input"]["file"],
        "true_unbalance_level": input_df.attrs.get("true_level"),
        "methods": chosen,
        "operating_state": facts4["operating_state"],
        "p_unbalanced": round(facts4["p_unbalanced"], 3),
        "severity": facts4["severity_label"],
        "decision_source": facts4["source"],
        "action": action,
        "llm_used": use_llm,
        "jev_used": use_jev,
    }
    (run_dir / "decision.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    _summary(run_dir, result, facts3)
    print(f"[run] action: {action['level']}  (P(unbalanced)={result['p_unbalanced']}, severity={result['severity']})")
    return result


# ---------------------------------------------------------------------------
# Helpers for each step
# ---------------------------------------------------------------------------
def _write(run_dir, number, key, facts, decision_text, use_llm):
    spec = agents.AGENTS[key]
    explanation = agents.explain(key, facts, decision_text, use_llm)
    report_writer.write_agent_file(run_dir, number, spec["name"], spec["role"], facts, decision_text, explanation)


def _choose_method(thread, ev, use_jev):
    """Ask Jev 'zscore or fft?'; fall back to the documented rule."""
    if use_jev:
        answers = jev_client.ask(strategy.evidence_as_text(thread, ev), jev_client.strategy_question())
        if answers and "method" in answers:
            choice, probs = jev_client.read_choice(answers["method"])
            if choice in ("zscore", "fft"):
                return choice, f"Jev model '{config.JEV_MODEL}'", {k: round(v, 2) for k, v in probs.items()}
    method, reason = strategy.rule_recommendation(ev)
    return method, f"rule fallback: {reason}", None


def _analyse(baseline_table, input_table, chosen):
    """Score every window with both methods; keep the chosen one for decisions."""
    per_thread = {}
    any_flag = np.zeros(len(input_table), dtype=bool)
    for t in config.VIBRATION_COLUMNS:
        rms_stats = fit_baseline_stats(baseline_table, f"{t}_rms")
        fft_stats = fit_baseline_stats(baseline_table, f"{t}_amp_1x")
        input_table[f"{t}_z_rms"] = zscores(input_table, f"{t}_rms", rms_stats, by_state=True)
        input_table[f"{t}_z_fft"] = zscores(input_table, f"{t}_amp_1x", fft_stats, by_state=True)
        z_global = zscores(input_table, f"{t}_rms", rms_stats, by_state=False)

        flags_z = flag_anomalies(input_table[f"{t}_z_rms"].to_numpy())
        flags_f = flag_anomalies(input_table[f"{t}_z_fft"].to_numpy())
        chosen_flags = flags_f if chosen[t] == "fft" else flags_z
        input_table[f"{t}_flag"] = chosen_flags
        any_flag |= chosen_flags
        per_thread[t] = {
            "method": chosen[t],
            "anomaly_rate_chosen": round(float(chosen_flags.mean()), 3),
            "anomaly_rate_zscore": round(float(flags_z.mean()), 3),
            "anomaly_rate_fft": round(float(flags_f.mean()), 3),
            "anomaly_rate_global_z": round(float(flag_anomalies(z_global).mean()), 3),
            "median_z_chosen": round(float(np.median(input_table[f"{t}_z_fft" if chosen[t] == "fft" else f"{t}_z_rms"])), 2),
        }
    input_table["any_flag"] = any_flag

    levels = severity_model.predict_levels(input_table)
    return {
        "n_windows": int(len(input_table)),
        "state_counts": {k: int(v) for k, v in input_table["state"].value_counts().items()},
        "per_thread": per_thread,
        "anomaly_rate_any": round(float(any_flag.mean()), 3),
        "severity_model_median_level": None if levels is None else int(np.median(levels)),
    }


def _decide(input_table, facts3, chosen, use_jev):
    """Final health decision: Jev model if available, otherwise transparent rules."""
    state_mode = Counter(input_table["state"]).most_common(1)[0][0]
    rate = facts3["anomaly_rate_any"]
    model_level = facts3["severity_model_median_level"]

    if use_jev:
        state_text = (
            f"Rotating shaft vibration analysis over {facts3['n_windows']} windows. "
            f"Windows per speed state: {facts3['state_counts']}. "
            f"Methods per sensor thread: {chosen}. "
            f"Share of windows flagged as unusual compared with HEALTHY windows of the SAME speed state: "
            f"{rate:.0%} (healthy machines show about 0-5%). Per thread: "
            + "; ".join(f"{t}: {r['anomaly_rate_chosen']:.0%} (median z {r['median_z_chosen']})"
                        for t, r in facts3["per_thread"].items())
            + (f". A trained Random Forest predicts unbalance level {model_level} on a 0-4 scale." if model_level is not None else ".")
        )
        answers = jev_client.ask(state_text, jev_client.health_questions(sorted(facts3["state_counts"])))
        if answers and {"operating_state", "unbalanced", "severity"} <= set(answers):
            state, _ = jev_client.read_choice(answers["operating_state"])
            p = jev_client.read_noul(answers["unbalanced"])
            sev, _ = jev_client.read_score(answers["severity"])
            sev = max(0, min(4, sev))
            return {"operating_state": state or state_mode, "p_unbalanced": p, "severity_index": sev,
                    "severity_label": jev_client.SEVERITY_LEVELS[sev],
                    "source": f"Jev model '{config.JEV_MODEL}'", "jev_state_text": state_text}

    # ---- rule fallback (documented in docs/ARCHITECTURE.md) ----
    p = min(1.0, rate / 0.5)                         # half the windows unusual -> certain
    if model_level is not None:
        sev = model_level                            # trust the trained model for severity
    else:
        sev = int(np.digitize(rate, [0.1, 0.3, 0.5, 0.8]))   # 0..4 from the anomaly rate
    return {"operating_state": state_mode, "p_unbalanced": p, "severity_index": sev,
            "severity_label": jev_client.SEVERITY_LEVELS[sev],
            "source": "rule fallback (anomaly rate" + (" + Random Forest severity)" if model_level is not None else ")")}


def _summary(run_dir, r, facts3):
    lines = [
        f"# Run summary - {r['run_folder']}",
        "",
        f"- Input file: **{r['file']}**" + (f" (true unbalance level {r['true_unbalance_level']}, used only to check results)"
                                         if r["true_unbalance_level"] is not None else ""),
        f"- crewAI LLM used: {r['llm_used']}; Jev decision model used: {r['jev_used']}",
        f"- Methods chosen: " + ", ".join(f"{t}: {m.upper()}" for t, m in r["methods"].items()),
        f"- Operating state: {r['operating_state']}",
        f"- Probability of unbalance: {r['p_unbalanced']}",
        f"- Severity: {r['severity']}",
        f"- **Action: {r['action']['level']}**",
        "",
        "## Agent logs",
        "",
        "1. [Data Inspector](01_data_inspector.md)",
        "2. [Strategy Advisor](02_strategy_advisor.md)",
        "3. [Signal Analyst](03_signal_analyst.md)",
        "4. [Decision Maker](04_decision_maker.md)",
        "5. [Action Officer](05_action_officer.md)",
        "",
        "## Plots",
        "",
        "![spectrum](spectrum_comparison.png)",
        "",
        "![z-scores](zscore_timeline.png)",
        "",
        "![states](states.png)",
    ]
    report_writer.write_summary(run_dir, lines)
