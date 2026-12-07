"""
pipeline.py
===========
Purpose : The conductor. Runs the five agent steps in order. KNIME does all
          the data processing and modelling; the agents decide, guide KNIME
          and act.

    Sensor CSVs (0E = healthy baseline, input = file to check)
       |
    [1] Data Inspector   Python copies the files to knime_io/ and runs
                         KNIME 01_feature_engine (windows, RMS, FFT features).
                         The agent examines KNIME's feature tables.          -> 01_data_inspector.md
       |
    [2] Strategy Advisor measures evidence on the healthy features; the Jev
                         model decides z-score or FFT per thread; the
                         decision is written to knime_io/control.csv,
                         which steers KNIME's Rule Engine nodes.             -> 02_strategy_advisor.md
       |
    [3] Signal Analyst   runs KNIME 02_analysis_engine (k-Means speed
                         states, z-scores per state, flags with the chosen
                         method, Random Forest severity prediction) and
                         reads the results.                                  -> 03_signal_analyst.md
       |
    [4] Decision Maker   Jev: operating state, P(unbalanced), severity     -> 04_decision_maker.md
       |
    [5] Action Officer   ticket + action log + JSON for n8n                -> 05_action_officer.md
       |
    00_run_summary.md + decision.json + window_results.csv + plots
"""

import json
import shutil
from collections import Counter
from pathlib import Path

import numpy as np

import config
from src import actions, agents, jev_client, knime_runner, plots, report_writer, strategy


def run(input_path, baseline_path=None, use_llm=None, use_jev=None, reuse_features=False):
    """Run the whole workflow on one input file. Returns the final decision dict."""
    input_path = Path(input_path)
    baseline_path = Path(baseline_path or (config.DATA_DIR / config.BASELINE_FILE))
    for p in (input_path, baseline_path):
        if not reuse_features and not p.exists():
            raise FileNotFoundError(f"{p} not found. Put the dataset CSVs in {config.DATA_DIR}.")

    use_llm = agents.llm_available() if use_llm is None else use_llm
    use_jev = jev_client.is_available() if use_jev is None else use_jev
    print(f"[run] crewAI LLM: {'ON' if use_llm else 'OFF (offline templates)'}; "
          f"Jev decision model: {'ON' if use_jev else 'OFF (rule fallback)'}; KNIME mode: {config.KNIME_MODE}")

    # ---------------- Step 1: Data Inspector (KNIME feature engine) ----------------
    knime_runner.write_control()                                   # methods not decided yet
    if reuse_features:                                             # light mode for 8 GB laptops
        status_features = knime_runner.reuse_shared_features(input_path, baseline_path)
    else:
        knime_runner.prepare_inputs(input_path, baseline_path)
        status_features = knime_runner.run_workflow(config.WORKFLOW_FEATURES)
    feats_in = knime_runner.read_output("features_input.csv")
    feats_base = knime_runner.read_output("features_baseline.csv")

    run_dir = report_writer.create_run_dir()
    print(f"[run] folder: {run_dir}")
    true_level = _level_from_name(input_path.name)
    facts1 = {
        "engine": status_features,
        "input": _profile(feats_in, input_path.name),
        "baseline": _profile(feats_base, baseline_path.name),
    }
    _write(run_dir, 1, "inspector", facts1,
           f"KNIME feature tables accepted for analysis ({status_features}).", use_llm)

    # ---------------- Step 2: Strategy Advisor (decides, then guides KNIME) ----------------
    evidence = strategy.thread_evidence(feats_base)
    chosen, decided_by, lines = {}, {}, []
    for thread, ev in evidence.items():
        method, source, probs = _choose_method(thread, ev, use_jev)
        chosen[thread], decided_by[thread] = method, source
        lines.append(f"- **{thread} -> {method.upper()}** (decided by {source}"
                     + (f"; probabilities {probs}" if probs else "") + ")")
    control = knime_runner.write_control(chosen)                   # <- this is how the agent guides KNIME
    lines.append(f"\nWritten to `knime_io/control.csv` for KNIME: `{control}`")
    facts2 = {"evidence": evidence, "chosen": chosen, "decided_by": decided_by, "control_csv": control}
    _write(run_dir, 2, "strategist", facts2, "\n".join(lines), use_llm)

    # ---------------- Step 3: Signal Analyst (KNIME analysis engine) ----------------
    status_analysis = knime_runner.run_workflow(config.WORKFLOW_ANALYSIS)
    results = knime_runner.read_output("window_results.csv")
    states = knime_runner.read_output("states.csv")
    results, state_names = _name_states(results, states)
    facts3 = _summarise_results(results, chosen, state_names, status_analysis)
    results.to_csv(run_dir / "window_results.csv", index=False)
    plots.zscore_timeline(results, run_dir)
    plots.states_plot(results, run_dir)
    _write(run_dir, 3, "analyst", facts3,
           "KNIME flagged windows using the method chosen for each thread "
           "(the other method's rates are shown only for comparison).", use_llm)

    # ---------------- Step 4: Decision Maker ----------------
    facts4 = _decide(results, facts3, chosen, use_jev)
    _write(run_dir, 4, "decider", facts4,
           f"Operating state **{facts4['operating_state']}**, P(unbalanced) = "
           f"**{facts4['p_unbalanced']:.2f}**, severity **{facts4['severity_label']}** "
           f"(source: {facts4['source']}).", use_llm)

    # ---------------- Step 5: Action Officer ----------------
    action = actions.choose_action(facts4["p_unbalanced"], facts4["severity_index"], facts4["operating_state"])
    action = actions.execute(action, run_dir, {"file": input_path.name, **facts4})
    _write(run_dir, 5, "actor", dict(action), f"Action level **{action['level']}** executed.", use_llm)

    # ---------------- Summary ----------------
    shutil.copyfile(knime_runner.io_path("control.csv"), run_dir / "control.csv")
    result = {
        "run_folder": run_dir.name,
        "file": input_path.name,
        "true_unbalance_level": true_level,
        "methods": chosen,
        "operating_state": facts4["operating_state"],
        "p_unbalanced": round(facts4["p_unbalanced"], 3),
        "severity": facts4["severity_label"],
        "decision_source": facts4["source"],
        "action": action,
        "engine": status_analysis,
        "llm_used": use_llm,
        "jev_used": use_jev,
    }
    (run_dir / "decision.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    _summary(run_dir, result)
    print(f"[run] action: {action['level']}  (P(unbalanced)={result['p_unbalanced']}, severity={result['severity']})")
    return result


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _level_from_name(name):
    """'3E.csv' -> 3 (true unbalance level, used only to check results)."""
    return int(name[0]) if name[:1].isdigit() else None


def _profile(features, file_name):
    """Facts about one file, read from KNIME's feature table."""
    facts = {
        "file": file_name,
        "windows": int(len(features)),
        "minutes_analysed": round(len(features) * config.WINDOW_SECONDS / 60, 1),
        "rpm_min": round(float(features["rpm_mean"].min()), 1),
        "rpm_max": round(float(features["rpm_mean"].max()), 1),
        "missing_values": int(features.isna().sum().sum()),
        "threads": {},
    }
    for col in config.VIBRATION_COLUMNS:
        facts["threads"][col] = {
            "rms_mean": round(float(features[f"{col}_rms"].mean()), 5),
            "rms_max": round(float(features[f"{col}_rms"].max()), 5),
            "amp_1x_mean": round(float(features[f"{col}_amp_1x"].mean()), 5),
        }
    return facts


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


def _name_states(results, states):
    """KNIME's k-Means calls clusters cluster_0, cluster_1 ... in random order.
    Sort them by their RPM centre and rename them low_speed / medium_speed / high_speed."""
    order = states.sort_values("rpm_centre")["Cluster"].tolist()
    names = ["low_speed", "medium_speed", "high_speed"] if len(order) == 3 else \
            [f"speed_{i + 1}" for i in range(len(order))]
    mapping = dict(zip(order, names))
    results = results.copy()
    results["state"] = results["Cluster"].map(mapping)
    results["start_s"] = results["window_id"] * config.WINDOW_SECONDS + config.SKIP_SECONDS
    centres = {mapping[c]: round(float(r), 1) for c, r in zip(states["Cluster"], states["rpm_centre"])}
    return results, centres


def _summarise_results(results, chosen, state_centres, engine_status):
    thr = config.Z_THRESHOLD
    per_thread = {}
    for k, t in enumerate(config.VIBRATION_COLUMNS, start=1):
        r = {
            "method": chosen[t],
            "anomaly_rate_chosen": round(float(results[f"flag_{k}"].mean()), 3),
            "anomaly_rate_zscore": round(float((results[f"z_rms_{k}"] > thr).mean()), 3),
            "anomaly_rate_fft": round(float((results[f"z_fft_{k}"] > thr).mean()), 3),
            "median_z_chosen": round(float(results[f"z_fft_{k}" if chosen[t] == "fft" else f"z_rms_{k}"].median()), 2),
        }
        if f"z_global_{k}" in results:
            r["anomaly_rate_global_z"] = round(float((results[f"z_global_{k}"] > thr).mean()), 3)
        per_thread[t] = r
    flag_cols = [f"flag_{k}" for k in (1, 2, 3)]
    any_flag = results[flag_cols].max(axis=1)
    level = None
    if "Prediction (level)" in results:
        level = int(np.median(results["Prediction (level)"].astype(float)))
    return {
        "engine": engine_status,
        "n_windows": int(len(results)),
        "speed_states_rpm_centres": state_centres,
        "state_counts": {k: int(v) for k, v in results["state"].value_counts().items()},
        "per_thread": per_thread,
        "anomaly_rate_any": round(float(any_flag.mean()), 3),
        "severity_model_median_level": level,
    }


def _decide(results, facts3, chosen, use_jev):
    """Final health decision: Jev model if available, otherwise transparent rules."""
    state_mode = Counter(results["state"]).most_common(1)[0][0]
    rate = facts3["anomaly_rate_any"]
    model_level = facts3["severity_model_median_level"]

    if use_jev:
        state_text = (
            f"Rotating shaft vibration analysis over {facts3['n_windows']} windows. "
            f"Windows per speed state: {facts3['state_counts']}. Methods per sensor thread: {chosen}. "
            f"Share of windows flagged as unusual compared with HEALTHY windows of the SAME speed state: "
            f"{rate:.0%} (healthy machines show about 0-5%). Per thread: "
            + "; ".join(f"{t}: {r['anomaly_rate_chosen']:.0%} (median z {r['median_z_chosen']})"
                        for t, r in facts3["per_thread"].items())
            + (f". A Random Forest trained in KNIME predicts unbalance level {model_level} on a 0-4 scale."
               if model_level is not None else ".")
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

    # ---- rule fallback (documented in docs/02_ARCHITECTURE.md) ----
    p = min(1.0, rate / 0.5)                              # half the windows unusual -> certain
    sev = model_level if model_level is not None else int(np.digitize(rate, [0.1, 0.3, 0.5, 0.8]))
    return {"operating_state": state_mode, "p_unbalanced": p, "severity_index": int(sev),
            "severity_label": jev_client.SEVERITY_LEVELS[int(sev)],
            "source": "rule fallback (anomaly rate" + (" + KNIME Random Forest severity)" if model_level is not None else ")")}


def _summary(run_dir, r):
    lines = [
        f"# Run summary - {r['run_folder']}",
        "",
        f"- Input file: **{r['file']}**" + (f" (true unbalance level {r['true_unbalance_level']}, used only to check results)"
                                         if r["true_unbalance_level"] is not None else ""),
        f"- Data-processing engine: {r['engine']}",
        f"- crewAI LLM used: {r['llm_used']}; Jev decision model used: {r['jev_used']}",
        "- Methods chosen: " + ", ".join(f"{t}: {m.upper()}" for t, m in r["methods"].items()),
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
        "![z-scores](zscore_timeline.png)",
        "",
        "![states](states.png)",
    ]
    report_writer.write_summary(run_dir, lines)
