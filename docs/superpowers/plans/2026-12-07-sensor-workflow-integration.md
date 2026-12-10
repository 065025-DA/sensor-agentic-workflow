# Sensor Workflow Integration Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make each maintenance decision traceable to the correct dataset, fresh KNIME outputs, and the strategy and health decisions accepted for that run.

**Architecture:** Preserve the KNIME workflows and fixed CSV contract. Validate inputs and outputs at the Python boundaries, protect shared I/O for the duration of a run, and record Jev acceptance or rule fallback for each decision.

**Tech Stack:** Python, pandas, NumPy, requests, pytest, existing KNIME batch/manual/simulate modes.

**Spec:** [Sensor workflow integration hardening](../specs/2026-12-07-sensor-workflow-integration-design.md)

## Global Constraints

- This document is for review. Implementation requires approval of the plan.
- Keep KNIME workflows, shared data and model artifacts, teammates' files, and n8n configuration untouched. The implementation targets below are proposed for ownership review. Treat any target owned by a teammate as a coordination dependency before editing it.
- Preserve the CLI commands and flags, successful API shape and legacy decision keys, five report filenames, three-sensor control CSV schema, and all three KNIME modes.
- Permit `undecided` during feature extraction only. At analysis launch require three valid method labels and a finite threshold. Treat `z == threshold` as unflagged, matching the archive.
- Preserve inclusive strategy thresholds and absolute correlation. Preserve action thresholds, Random Forest median aggregation, and the simulation severity fallback.
- Use the current dependencies and standard library. Mock HTTP and KNIME for routine regression checks. Use temporary locations for all test artifacts.
- Each task has a red/green cycle. Once implementation is authorized, checkpoint each verified task with a focused commit if repository write access permits.

## File Map

| Proposed target | Responsibility |
| --- | --- |
| `src/knime_runner.py` | Shared dataset mapping and staging, I/O lock, control preflight and workflow output lifecycle |
| `src/strategy.py` | Evidence validity and full-precision fallback rules |
| `src/jev_client.py` | Response validation, compatibility wrapper and bounded failure reasons |
| `src/pipeline.py` | Locks the full inference run, validates stage tables, records provenance and controls publication |
| `main.py`, `api.py` | Coordination targets for CLI training/share locking and unattended API errors. These changes require confirmed ownership. |
| `tests/test_dataset_reuse.py`, `tests/test_strategy_precision.py`, `tests/test_jev_validation.py`, `tests/test_knime_lifecycle.py`, `tests/test_pipeline_integration.py`, `tests/test_api_contract.py` | Add focused regressions without rewriting the existing tests or simulator |

## Review Focus

- A path such as `30E.csv` or `3backup.csv` must never select the 3E feature table. Task 1 tests this.
- A constant-RPM baseline can still justify FFT through periodicity. Task 2 tests this.
- A JSON boolean can coerce to a valid-looking probability or severity. Task 3 tests this.
- A failed batch process can leave a fresh-looking, complete set of outputs. Task 4 tests this.
- A Jev probability of 0.6999 with high severity must produce WATCH and remain distinguishable from 0.70 in decision JSON. Task 6 tests this.

## Task 1 — Identify datasets and stage the right features

**Files:** `src/knime_runner.py`, `src/pipeline.py`, new `tests/test_dataset_reuse.py`.

**Interfaces:** Add `dataset_level(path: str | Path) -> int | None` in the runner. Keep `reuse_shared_features(input_file, baseline_file) -> str` and the public pipeline signature.

- [ ] Write `test_dataset_level_exact_name`. Assert each basename from `0E.csv` to `4E.csv` maps to its level under any parent directory. Assert `30E.csv`, `3backup.csv`, `5E.csv`, and an empty basename map to `None`. Treat the bundled names as case-sensitive. Raw analysis still accepts arbitrary filenames and reports unknown truth for unmatched names.
- [ ] Write `test_reuse_preflights_both_tables_and_model`. Seed sentinel destination files. Assert an unrecognized dataset, a missing second table, or a missing shared ZIP in real mode raises before any sentinel changes. Assert a previously staged ZIP cannot satisfy shared-mode preflight. Assert custom input and baseline roles remain ordered correctly, and raw paths need not exist in reuse mode. In simulate mode with no shared ZIP, assert the run can still use the simulator's existing optional model behavior.
- [ ] Run `python -m pytest -q tests/test_dataset_reuse.py tests/test_knime_runner.py`. Confirm the new tests expose the missing resolver and incomplete preflight.
- [ ] Implement the exact basename resolver and use it for truth metadata and both reuse paths. Reject invalid reuse names with a message listing the supported files. Resolve both feature files and the required real-mode model before copying any file. For real raw analysis, check for the configured staged ZIP before running workflow 01. Keep the existing destination names and return string.
- [ ] Repeat the targeted command. All targeted tests must pass. Checkpoint as `fix: resolve shared sensor datasets exactly`.

## Task 2 — Keep strategy evidence at full precision

**Files:** `src/strategy.py`, new `tests/test_strategy_precision.py`.

**Interfaces:** Keep `thread_evidence(baseline_table)`, `rule_recommendation(ev)`, and `evidence_as_text(thread, ev)`. Retain numeric `periodicity` and `speed_dependence` entries. Add `correlation_defined: bool` and `pair_count: int` to each evidence entry returned by `thread_evidence`.

- [ ] Write tests for periodicity `0.1999, 0.20, 0.2001` and absolute correlation `0.4999, 0.50, 0.5001`, including negative correlation, with the documented default thresholds patched in. Verify a median of 0.1999 survives aggregation and falls below the FFT threshold. Construct finite, nonconstant data with correlation near 0.4999 and assert aggregation preserves it. Assert constant RPM or RMS yields `correlation_defined is False`, the actual pair count, the legacy numeric zero, and FFT when periodicity is 0.20. Parameterize empty frames, missing columns, and NaN or Infinity to expect a descriptive `ValueError`.
- [ ] Run `python -m pytest -q tests/test_strategy_precision.py tests/test_strategy.py`. Confirm failure on premature rounding and invalid evidence.
- [ ] Validate the baseline columns used by the strategy before computing medians or Pearson correlations. Require finite values and periodicity in [0,1]. Detect insufficient pairs and constant vectors before calling NumPy. Pass full precision into the rule and prompt. Describe undefined correlation as unavailable in the prompt and use the periodicity result alone. Keep legacy evidence dictionaries that omit the new keys usable.
- [ ] Repeat the targeted command. Checkpoint as `fix: retain strategy evidence precision`.

## Task 3 — Validate Jev responses at the client boundary

**Files:** `src/jev_client.py`, new `tests/test_jev_validation.py`.

**Interfaces:** Keep `ask(state, questions) -> dict | None` and existing `read_choice`, `read_noul`, and `read_score` return shapes. Add `ask_with_status(state: str, questions: dict) -> tuple[dict | None, str | None]`. On success return the original answers mapping and `None`. On failure return `None` and one of `timeout`, `network_error`, `http_error`, `invalid_response`.

- [ ] Test success through the existing HTTP mock for explicit choice, choice inferred from a valid map, both supported noul shapes, and integer score or valid index map. Assert the endpoint and request body remain unchanged. Test bad JSON, root arrays, empty answers, missing required entries, wrong nested types, unknown labels, invalid score indices, fractional severity, boolean numerics, NaN, Infinity and probabilities outside [0,1]. Test timeout, connection failure and HTTP error categories. Assert a malformed availability answer returns false.
- [ ] Run `python -m pytest -q tests/test_jev_validation.py tests/test_jev_client.py`. Confirm the malformed inputs expose the previous failure behavior.
- [ ] Validate the envelope and each requested answer against its question type and criteria. Accept finite numbers and existing numeric string forms with explicit rejection of booleans. For choice, validate the explicit label and any supplied map against allowed labels. Preserve explicit-label precedence and the map maximum when the label is absent. For score, require integer values and keys in [0,4] for the existing five-level question. For noul accept scalar, nested true/false, or the legacy probability field. Validate supplied probability values without requiring a complete map or exact normalization. Sort exception handling so timeout is distinguishable from a general network error. Keep the requests timeout and avoid exposing body content or credentials in diagnostics.
- [ ] Repeat the targeted command. Checkpoint as `fix: validate typed Jev answers and classify failures`.

## Task 4 — Make stale workflow outputs unusable

**Files:** `src/knime_runner.py`, `src/pipeline.py`, new `tests/test_knime_lifecycle.py`. The `main.py` training/share call sites are a coordination dependency for complete cross-entry-point locking.

**Interfaces:** Add `io_lock() -> ContextManager[None]` and `KnimeBusyError(RuntimeError)` in the runner. Keep `run_workflow(name) -> str`. Inference, training and share each acquire the same lock once around their complete I/O transaction.

- [ ] Test that a separate process holding the lock prevents a same-directory competitor from changing `control.csv`. Verify release on exception, independent directories, and equivalent paths referring to the same directory. Test stale output from the previous stage, one omitted output, a nonzero exit even with both files created, and timeout with captured diagnostics. Test repeated manual runs with a stubbed confirmation callback, one that recreates both outputs and one that creates neither. Test unknown mode or workflow and invalid analysis control fail before old outputs are removed.
- [ ] Run `python -m pytest -q tests/test_knime_lifecycle.py tests/test_knime_runner.py`. Confirm failure against the old timestamp check and missing lock.
- [ ] Use an OS-backed exclusive lock held on a persistent file in the resolved I/O directory. Use `fcntl.flock` on POSIX and a nonblocking byte-range lock with `msvcrt` on Windows. Keep the file in place on release. Acquire before preflight writes, hold through action publication and release on every exit. Apply the same boundary to the existing CLI training and share handlers once ownership is confirmed.
- [ ] Validate mode, known workflow, batch executable/workflow directory, and analysis control before retiring expected outputs. Delete only the known output paths for the selected stage. For training, include the real ZIP or simulation joblib artifact in the stage's expected outputs. Reject missing training inputs before training starts and avoid reusing a previous feature-level file for missing raw data. For batch, use a single monotonic deadline for subprocess and output checks. Capture logs on exit and timeout and raise on nonzero exit before accepting files. For manual mode, retire files before prompting and check outputs after the operator confirms. For simulation, preserve the existing simulator and testing-only status. Require all expected output files to have been recreated.
- [ ] Repeat the targeted command. Run locking tests on POSIX and Windows before claiming both platforms verified. Checkpoint as `fix: serialize KNIME runs and reject stale workflow outputs`.

## Task 5 — Validate the analysis handoff before any action

**Files:** `src/pipeline.py`, new `tests/test_pipeline_integration.py`.

**Interfaces:** Add `_validate_features(features: pd.DataFrame, name: str) -> None` and `_validate_analysis(results, states, feats_in, control, *, require_prediction: bool) -> None`. Consume the control dictionary returned by `write_control` and compare results against exactly those settings.

- [ ] Build minimal valid stage CSVs in temporary directories. Parameterize empty/absent required columns, NaN or Infinity, duplicate IDs, a dropped or extra input window ID, unknown cluster, duplicate cluster rows, invalid flag or severity values, and selected scores of exactly 3.0 at a threshold of 3.0. Assert valid equality yields flag zero, a mismatched flag fails, and no failure emits decision JSON, a ticket, or an action-history row. Assert simulation without predictions still reaches the documented rate fallback. Test equal RPM centres and tied state counts with reordered rows.
- [ ] Run `python -m pytest -q tests/test_pipeline_integration.py -k 'handoff or state_order'`. Confirm failing cases catch absent validation or nondeterministic ties.
- [ ] Check both nonempty feature tables before profiling or selecting strategies. Validate unique integral IDs, finite RPM and consumed feature columns. For analysis also validate finite RMS/FFT scores, optional global scores when used, cluster references and finite centres, input/output ID-set equality, binary flags and prediction levels 0–4. Require predictions in real mode. Reject missing or invalid scores that make baseline coverage unusable. Check whether each assigned centre has usable baseline support during real acceptance. Broader RPM limits and minimum cluster occupancy remain follow-up decisions. Sort states by RPM then cluster ID and resolve ties in state counts by that order. Record tied centres.
- [ ] Repeat the targeted command. Checkpoint as `fix: validate KNIME handoff before maintenance decisions`.

## Task 6 — Record what made each decision

**Files:** `src/pipeline.py`, `tests/test_pipeline_integration.py`.

**Interfaces:** Consume `ask_with_status`. Preserve `decision_source` as the health source string. Add `jev_enabled`, `strategy_sources` keyed by vibration thread, and `health_source`. Stage source objects have `source` (`jev` or `rule`), `model` (accepted name or null) and `fallback_reason` (category or null). Define `jev_used` as true when any strategy or health Jev answer was accepted.

- [ ] Test a run with one accepted strategy answer, one invalid response, one timeout, and a partial health response. Assert per-thread sources, whole-group health fallback, and `jev_enabled is True` with `jev_used is True`. Test all attempts fail, explicitly offline, and all answers succeed. Assert fallback source records distinguish `disabled`, probe failure and per-call failure. Test 0.6999 / high yields WATCH while 0.70 / high yields CRITICAL. Test a rate just below 0.15 with fallback yields NORMAL. Assert the public probability reproduces the action, strict JSON succeeds, and the archived control matches the analysis input byte for byte.
- [ ] Run `python -m pytest -q tests/test_pipeline_integration.py -k 'provenance or action_threshold'`. Confirm failure on old enablement reporting, rounding or failure handling.
- [ ] Probe only for auto-detected Jev enablement. Retain the probe failure category for unavailable runs. Use the validated response per strategy and as an all-or-nothing group for health. Keep the rule explanation and distinguish the anomaly-rate heuristic score from a Jev probability in the deterministic report text. Carry full precision through aggregation, decision and JSON, with display formatting in Markdown. Copy the control snapshot immediately before invoking analysis while holding the lock. Add to inspector facts the input and baseline source names, feature and model file identities with SHA-256 for staged artifacts, and the effective sampling, window and skip settings. Record observed crewAI or template provenance per stage from the existing explanation path. Write strict JSON using `allow_nan=False` and preserve the other existing fields.
- [ ] Repeat the targeted command. Checkpoint as `fix: report accepted decisions and exact action inputs`.

## Task 7 — Verify normal entry points and the real handoff

**Files:** New `tests/test_api_contract.py`. The `api.py` request validation and busy-response mapping are a coordination dependency. Use the existing CLI and n8n interfaces for verification.

- [ ] With Flask's test client and a stubbed pipeline, assert a valid current n8n request preserves status 200, flags and decision fields. Assert non-object JSON, strings in boolean fields, and filenames resolving outside the data directory are rejected with 400 before dispatch. Assert manual mode maps to an explicit configuration error and a held lock maps to 409. Preserve the existing missing-file 404 and execution-error 500 behaviors.
- [ ] Run `python -m pytest -q tests/test_api_contract.py`. Confirm the new invalid-input and busy cases fail before any authorized API edit.
- [ ] Once ownership is confirmed, validate request fields before constructing paths or calling the pipeline. Resolve names within the configured data directory and map the lock exception explicitly. Keep the default request values and response schema. Checkpoint after passing the targeted suite as `fix: preserve unattended API contract on invalid or busy runs`.
- [ ] Run `PYTHONDONTWRITEBYTECODE=1 python -m pytest -p no:cacheprovider -q` and `git diff --check`. Record the actual test count. Exercise CLI raw and reuse inference with offline fixtures and temporary paths. Verify the branch diff contains only approved files and the KNIME archive hash still matches `docs/validation.md`.
- [ ] On the configured college host, follow the existing handover and run `python main.py batch --reuse-features --offline` with real KNIME. Preserve actual run folders and report whether 0E is NORMAL and 3E/4E are WATCH or CRITICAL. Repeat the control-switch comparison with identical features and record actual flag changes and RF predictions. Run a separate enabled-model check with `python main.py run --input 3E.csv --reuse-features`. Record accepted Jev answers, fallback categories and crewAI or template provenance. A missing host, model, or archive import is pending acceptance evidence. Keep simulation results labelled. Independent-recording severity evaluation remains a follow-up.

## Review and rollout

Review Tasks 1–3 as local interface changes, then Tasks 4–6 as one integration sequence. Confirm ownership of the entry-point files before authorizing the relevant edits in Tasks 4 and 7. Until those steps are done, coordinated locking across inference, training and share, and API status handling remain open. The plan preserves the existing reports, decision semantics and model artifacts, with stricter handling of invalid inputs and additive decision metadata.
