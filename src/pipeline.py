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

import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

import config
from src import actions, agents, jev_client, knime_runner, plots, report_writer, strategy


def run(input_path, baseline_path=None, use_llm=None, use_jev=None, reuse_features=False):
    """Run the whole workflow on one input file. Returns the final decision dict."""
    with knime_runner.io_lock():
        return _run(input_path, baseline_path, use_llm, use_jev, reuse_features)


def _run(input_path, baseline_path, use_llm, use_jev, reuse_features):
    input_path = Path(input_path)
    baseline_path = Path(baseline_path or (config.DATA_DIR / config.BASELINE_FILE))
    for p in (input_path, baseline_path):
        if not reuse_features and not p.exists():
            raise FileNotFoundError(f"{p} not found. Put the dataset CSVs in {config.DATA_DIR}.")

    if not reuse_features and config.KNIME_MODE != "simulate":
        model = knime_runner.io_path("severity_rf_model.zip")
        if not model.is_file():
            raise FileNotFoundError(f"Required KNIME model is missing: {model}")

    use_llm = agents.llm_available() if use_llm is None else use_llm
    unavailable_reason = "disabled"
    if use_jev is None:
        available, error = jev_client.availability_status()
        use_jev = available is not None
        unavailable_reason = f"probe_{error}" if error else None
    print(f"[run] crewAI LLM: {'ON' if use_llm else 'OFF (offline templates)'}; "
          f"Jev decision model: {'ON' if use_jev else 'OFF (rule fallback)'}; KNIME mode: {config.KNIME_MODE}")

    # ---------------- Step 1: Data Inspector (KNIME feature engine) ----------------
    initial_control = knime_runner.write_control()                  # methods not decided yet
    if reuse_features:                                             # light mode for 8 GB laptops
        status_features = knime_runner.reuse_shared_features(input_path, baseline_path)
    else:
        knime_runner.prepare_inputs(input_path, baseline_path)
        status_features = knime_runner.run_workflow(config.WORKFLOW_FEATURES)
    feats_in = knime_runner.read_output("features_input.csv")
    feats_base = knime_runner.read_output("features_baseline.csv")

    _validate_features(feats_in, "features_input.csv")
    _validate_features(feats_base, "features_baseline.csv")
    explanation_sources = {}
    run_dir = report_writer.create_run_dir()
    print(f"[run] folder: {run_dir}")
    true_level = _level_from_name(input_path.name)
    facts1 = {
        "engine": status_features,
        "input": _profile(feats_in, input_path.name),
        "baseline": _profile(feats_base, baseline_path.name),
        "artifacts": _artifact_identities(input_path, baseline_path, reuse_features),
        "window_settings": {key: initial_control[key] for key in ("sampling_rate", "window_samples", "skip_samples")},
    }
    explanation_sources["inspector"] = _write(run_dir, 1, "inspector", facts1,
           f"KNIME feature tables accepted for analysis ({status_features}).", use_llm)

    # ---------------- Step 2: Strategy Advisor (decides, then guides KNIME) ----------------
    evidence = strategy.thread_evidence(feats_base)
    chosen, decided_by, strategy_sources, lines = {}, {}, {}, []
    for thread, ev in evidence.items():
        method, source, probs, provenance = _choose_method(thread, ev, use_jev, unavailable_reason)
        strategy_sources[thread] = provenance
        chosen[thread], decided_by[thread] = method, source
        lines.append(f"- **{thread} -> {method.upper()}** (decided by {source}"
                     + (f"; probabilities {probs}" if probs else "") + ")")
    control = knime_runner.write_control(chosen)                   # <- this is how the agent guides KNIME
    lines.append(f"\nWritten to `knime_io/control.csv` for KNIME: `{control}`")
    facts2 = {"evidence": evidence, "chosen": chosen, "decided_by": decided_by,
              "strategy_sources": strategy_sources, "control_csv": control}
    explanation_sources["strategist"] = _write(run_dir, 2, "strategist", facts2, "\n".join(lines), use_llm)

    # ---------------- Step 3: Signal Analyst (KNIME analysis engine) ----------------
    shutil.copyfile(knime_runner.io_path("control.csv"), run_dir / "control.csv")
    status_analysis = knime_runner.run_workflow(config.WORKFLOW_ANALYSIS)
    results = knime_runner.read_output("window_results.csv")
    states = knime_runner.read_output("states.csv")
    _validate_analysis(results, states, feats_in, control, require_prediction=config.KNIME_MODE != "simulate")
    results, state_names = _name_states(results, states)
    facts3 = _summarise_results(results, chosen, state_names, status_analysis, control["z_threshold"])
    facts3["tied_rpm_centres"] = bool(states["rpm_centre"].duplicated().any())
    results.to_csv(run_dir / "window_results.csv", index=False)
    plots.zscore_timeline(results, run_dir)
    plots.states_plot(results, run_dir)
    explanation_sources["analyst"] = _write(run_dir, 3, "analyst", facts3,
           "KNIME flagged windows using the method chosen for each thread "
           "(the other method's rates are shown only for comparison).", use_llm)

    # ---------------- Step 4: Decision Maker ----------------
    facts4 = _decide(results, facts3, chosen, use_jev, unavailable_reason)
    score_label = "P(unbalanced)" if facts4["health_source"]["source"] == "jev" else "heuristic unbalance score"
    explanation_sources["decider"] = _write(run_dir, 4, "decider", facts4,
           f"Operating state **{facts4['operating_state']}**, {score_label} = "
           f"**{facts4['p_unbalanced']:.2f}**, severity **{facts4['severity_label']}** "
           f"(source: {facts4['source']}).", use_llm)

    # ---------------- Step 5: Action Officer ----------------
    action = actions.choose_action(facts4["p_unbalanced"], facts4["severity_index"], facts4["operating_state"])
    action = actions.execute(action, run_dir, {"file": input_path.name, **facts4})
    explanation_sources["actor"] = _write(run_dir, 5, "actor", dict(action), f"Action level **{action['level']}** executed.", use_llm)

    # ---------------- Summary ----------------
    result = {
        "run_folder": run_dir.name,
        "file": input_path.name,
        "true_unbalance_level": true_level,
        "methods": chosen,
        "operating_state": facts4["operating_state"],
        "p_unbalanced": facts4["p_unbalanced"],
        "severity": facts4["severity_label"],
        "decision_source": facts4["source"],
        "action": action,
        "engine": status_analysis,
        "llm_used": use_llm,
        "jev_enabled": use_jev,
        "jev_used": any(
            source["source"] == "jev" for source in (*strategy_sources.values(), facts4["health_source"])
        ),
        "strategy_sources": strategy_sources,
        "health_source": facts4["health_source"],
        "explanation_sources": explanation_sources,
    }
    (run_dir / "decision.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    _summary(run_dir, result)
    print(f"[run] action: {action['level']}  (P(unbalanced)={result['p_unbalanced']}, severity={result['severity']})")
    return result


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _artifact_identities(input_path, baseline_path, reuse_features):
    artifacts = {}
    for role, source in (("input", input_path), ("baseline", baseline_path)):
        staged = f"features_{role}.csv"
        feature_source = (
            config.SHARED_DIR / f"features_level_{knime_runner.dataset_level(source)}.csv"
            if reuse_features else knime_runner.io_path(staged)
        )
        artifacts[role] = {
            "dataset": str(source),
            "feature_source": str(feature_source),
            "feature_sha256": _digest(knime_runner.io_path(staged)),
        }
    model_name = "severity_rf_model.joblib" if config.KNIME_MODE == "simulate" else "severity_rf_model.zip"
    model = knime_runner.io_path(model_name)
    if model.is_file():
        source = config.SHARED_DIR / model_name if reuse_features and config.KNIME_MODE != "simulate" else model
        artifacts["model"] = {"source": str(source), "sha256": _digest(model)}
    return artifacts


def _digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _require_columns(table, columns, name):
    if table.empty:
        raise RuntimeError(f"{name} is empty.")
    missing = set(columns) - set(table.columns)
    if missing:
        raise RuntimeError(f"{name} is missing {', '.join(sorted(missing))}.")


def _require_finite(table, columns, name):
    _require_columns(table, columns, name)
    for column in columns:
        values = table[column]
        if (pd.api.types.is_bool_dtype(values) or not pd.api.types.is_numeric_dtype(values)
                or not np.isfinite(values).all()):
            raise RuntimeError(f"{name} requires finite numeric {column} values.")


def _validate_windows(table, name):
    ids = table["window_id"]
    if (ids % 1 != 0).any() or ids.duplicated().any():
        raise RuntimeError(f"{name} requires unique integral window_id values.")


def _validate_features(features, name):
    columns = ["window_id", "rpm_mean"]
    for sensor in config.VIBRATION_COLUMNS:
        columns.extend(f"{sensor}_{feature}" for feature in ("rms", "amp_1x", "periodicity"))
    for feature in ("amp_2x", "rpm_std"):
        columns.extend(column for column in features if column == feature or column.endswith(f"_{feature}"))
    _require_finite(features, columns, name)
    _validate_windows(features, name)
    for sensor in config.VIBRATION_COLUMNS:
        if not features[f"{sensor}_periodicity"].between(0, 1).all():
            raise RuntimeError(f"{name} requires {sensor}_periodicity values in [0, 1].")


def _validate_analysis(results, states, feats_in, control, *, require_prediction):
    name = "KNIME analysis window_results.csv"
    _require_columns(results, ["Cluster"], name)
    numeric = ["window_id", "rpm_mean"]
    level_column = "Prediction (level)"
    if require_prediction or level_column in results:
        numeric.append(level_column)
    for number in (1, 2, 3):
        numeric.extend((f"flag_{number}", f"z_fft_{number}", f"z_rms_{number}"))
        for optional in (f"z_global_{number}", f"Vibration_{number}_rms", f"Vibration_{number}_amp_1x"):
            if optional in results:
                numeric.append(optional)
    _require_finite(results, numeric, name)
    _validate_windows(results, name)
    if set(results["window_id"]) != set(feats_in["window_id"]):
        raise RuntimeError(f"{name} does not match the input window IDs.")

    states_name = "KNIME analysis states.csv"
    _require_columns(states, ["Cluster"], states_name)
    _require_finite(states, ["rpm_centre"], states_name)
    clusters = states["Cluster"]
    if clusters.isna().any() or clusters.duplicated().any():
        raise RuntimeError(f"{states_name} requires unique, nonempty cluster IDs.")
    if results["Cluster"].isna().any() or not results["Cluster"].isin(clusters).all():
        raise RuntimeError(f"{name} contains unmapped clusters.")

    for number in (1, 2, 3):
        score = f"z_fft_{number}" if control[f"method_{number}"] == "fft" else f"z_rms_{number}"
        flags = results[f"flag_{number}"]
        if not flags.isin([0, 1]).all() or not flags.eq(results[score] > control["z_threshold"]).all():
            raise RuntimeError(f"{name} flag_{number} does not match the selected analysis rule.")
    if level_column in results and not results[level_column].isin(range(5)).all():
        raise RuntimeError(f"{name} requires integral severity predictions in [0, 4].")


def _level_from_name(name):
    """'3E.csv' -> 3 (true unbalance level, used only to check results)."""
    return knime_runner.dataset_level(name)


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
    return "template" if not use_llm or explanation.startswith("*(crewAI agent failed:") else "crewai"


def _decision_provenance(reason=None):
    return {
        "source": "rule" if reason else "jev",
        "model": None if reason else config.JEV_MODEL,
        "fallback_reason": reason,
    }


def _choose_method(thread, ev, use_jev, unavailable_reason="disabled"):
    """Ask Jev for a method, or use the documented evidence rule."""
    reason = unavailable_reason
    if use_jev:
        answers, reason = jev_client.ask_with_status(
            strategy.evidence_as_text(thread, ev), jev_client.strategy_question()
        )
        if answers is not None:
            choice, probabilities = jev_client.read_choice(answers["method"])
            return choice, f"Jev model '{config.JEV_MODEL}'", probabilities, _decision_provenance()
    method, explanation = strategy.rule_recommendation(ev)
    return method, f"rule fallback: {explanation}", None, _decision_provenance(reason)


def _name_states(results, states):
    """KNIME's k-Means calls clusters cluster_0, cluster_1 ... in random order.
    Sort them by their RPM centre and rename them low_speed / medium_speed / high_speed."""
    order = states.sort_values(["rpm_centre", "Cluster"])["Cluster"].tolist()
    names = ["low_speed", "medium_speed", "high_speed"] if len(order) == 3 else \
            [f"speed_{i + 1}" for i in range(len(order))]
    mapping = dict(zip(order, names))
    results = results.copy()
    results["state"] = results["Cluster"].map(mapping)
    results["start_s"] = results["window_id"] * config.WINDOW_SECONDS + config.SKIP_SECONDS
    ordered_centres = states.set_index("Cluster").loc[order, "rpm_centre"]
    centres = {mapping[cluster]: round(float(rpm), 1) for cluster, rpm in ordered_centres.items()}
    return results, centres


def _summarise_results(results, chosen, state_centres, engine_status, threshold=None):
    thr = config.Z_THRESHOLD if threshold is None else threshold
    per_thread = {}
    for k, t in enumerate(config.VIBRATION_COLUMNS, start=1):
        r = {
            "method": chosen[t],
            "anomaly_rate_chosen": float(results[f"flag_{k}"].mean()),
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
        "anomaly_rate_any": float(any_flag.mean()),
        "severity_model_median_level": level,
    }


def _decide(results, facts3, chosen, use_jev, unavailable_reason="disabled"):
    """Final health decision: Jev model if available, otherwise transparent rules."""
    counts = Counter(results["state"])
    ordered_states = facts3["speed_states_rpm_centres"]
    state_mode = max(ordered_states, key=lambda state: counts[state])
    reason = unavailable_reason
    rate = facts3["anomaly_rate_any"]
    model_level = facts3["severity_model_median_level"]

    if use_jev:
        state_text = (
            f"Rotating shaft vibration analysis over {facts3['n_windows']} windows. "
            f"Windows per speed state: {facts3['state_counts']}. Methods per sensor thread: {chosen}. "
            f"Share of windows flagged as unusual compared with HEALTHY windows of the SAME speed state: "
            f"{rate:.12%} (healthy machines show about 0-5%). Per thread: "
            + "; ".join(f"{t}: {r['anomaly_rate_chosen']:.0%} (median z {r['median_z_chosen']})"
                        for t, r in facts3["per_thread"].items())
            + (f". A Random Forest trained in KNIME predicts unbalance level {model_level} on a 0-4 scale."
               if model_level is not None else ".")
        )
        answers, reason = jev_client.ask_with_status(
            state_text, jev_client.health_questions(sorted(facts3["state_counts"]))
        )
        if answers is not None:
            state, _ = jev_client.read_choice(answers["operating_state"])
            p = jev_client.read_noul(answers["unbalanced"])
            sev, _ = jev_client.read_score(answers["severity"])
            return {"operating_state": state, "p_unbalanced": p, "severity_index": sev,
                    "severity_label": jev_client.SEVERITY_LEVELS[sev],
                    "source": f"Jev model '{config.JEV_MODEL}'", "jev_state_text": state_text,
                    "health_source": _decision_provenance()}

    # ---- rule fallback (documented in docs/02_ARCHITECTURE.md) ----
    p = min(1.0, rate / 0.5)                              # half the windows unusual -> certain
    sev = model_level if model_level is not None else int(np.digitize(rate, [0.1, 0.3, 0.5, 0.8]))
    return {"operating_state": state_mode, "p_unbalanced": p, "severity_index": int(sev),
            "severity_label": jev_client.SEVERITY_LEVELS[int(sev)],
            "health_source": _decision_provenance(reason),
            "source": "rule fallback (anomaly rate" + (" + KNIME Random Forest severity)" if model_level is not None else ")")}


def _summary(run_dir, r):
    score_label = "Probability of unbalance" if r["health_source"]["source"] == "jev" else "Heuristic unbalance score"
    lines = [
        f"# Run summary - {r['run_folder']}",
        "",
        f"- Input file: **{r['file']}**" + (f" (true unbalance level {r['true_unbalance_level']}, used only to check results)"
                                         if r["true_unbalance_level"] is not None else ""),
        f"- Data-processing engine: {r['engine']}",
        f"- Explanation sources: {r['explanation_sources']}; Jev enabled: {r['jev_enabled']}; Jev used: {r['jev_used']}",
        "- Methods chosen: " + ", ".join(f"{t}: {m.upper()}" for t, m in r["methods"].items()),
        f"- Operating state: {r['operating_state']}",
        f"- {score_label}: {r['p_unbalanced']:.3f}",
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
