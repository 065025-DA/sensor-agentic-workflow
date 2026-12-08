# Action Officer, n8n automation and report: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Test and document the Action Officer, build the n8n automation (light mode), and produce the results analysis and final report with clearly marked gaps.

**Architecture:** `src/actions.py` already implements `choose_action` and `execute`; we pin its behaviour with tests and add plain-language comments. n8n is built by Sana by hand from click-by-click steps, calling `api.py`. Report is a `.docx` (+ `.pdf`) built from docs/11 and the team's existing sections.

**Tech Stack:** Python 3.11, pytest, Flask (`api.py`), n8n via `npx n8n`, openpyxl / matplotlib for table and charts, python-docx for the report.

**Spec:** `docs/superpowers/specs/2026-12-08-sana-actions-automation-design.md`

## Global Constraints

- Thresholds unchanged: `WATCH_PROBABILITY = 0.30`, `CRITICAL_PROBABILITY = 0.70` (config.py); comparisons are `>=`.
- CRITICAL needs `severity_index >= 3` ("high" or "severe").
- Light mode: `KNIME_MODE=simulate`, HTTP body `{"input_file": ..., "reuse_features": true, "offline": true}`.
- Simulated numbers are never reported as results; every gap reads `[PENDING: <what> — from <who>]`.
- Report written in impersonal past tense.
- Commit after every task, only to `sana-actions-automation`.

## Review Focus

1. P exactly 0.30 / 0.70 → must be WATCH / CRITICAL (with high severity), not the lower level. Tests in Task 1.
2. P ≥ 0.70 with severity 2 ("moderate") → WATCH, not CRITICAL. Test in Task 1.
3. NORMAL must not create a ticket file. Test in Task 1.
4. Two executions must give a log with one header and two data rows (header written only once). Test in Task 1.
5. A missing `0E.csv` must not stop the cross-check task; it becomes a PENDING gap (Task 3).

---

### Task 1: Action Officer tests, comments and rules doc

**Files:**
- Test: `tests/test_actions.py` (create)
- Modify: `src/actions.py` (comments only, unless a test fails)
- Create: `docs/action_rules.md`

**Interfaces:**
- Consumes: `actions.choose_action(p_unbalanced: float, severity_index: int, operating_state: str) -> {"level": str, "steps": list[str]}`; `actions.execute(action: dict, run_dir: Path, context: dict) -> dict` (adds `"ticket_file"` for WATCH/CRITICAL). `context` keys: `file, operating_state, p_unbalanced, severity_label`.
- Produces: nothing new for later tasks.

- [ ] **Step 1: Write the tests** (log redirected with `monkeypatch.setattr(config, "ACTIONS_LOG", tmp_path / "actions_log.csv")`)
  - `test_low_probability_is_normal`: P=0.1, sev 0 → `"NORMAL"`
  - `test_middle_probability_is_watch`: P=0.5, sev 2 → `"WATCH"`
  - `test_high_probability_high_severity_is_critical`: P=0.9, sev 4 → `"CRITICAL"`
  - `test_high_probability_low_severity_is_watch`: P=0.9, sev 1 → `"WATCH"`; P=0.9, sev 2 → `"WATCH"`
  - `test_boundaries`: P=0.29 → NORMAL; P=0.30 → WATCH; P=0.70, sev 3 → CRITICAL; P=0.69, sev 4 → WATCH
  - `test_execute_watch_writes_ticket_and_log`: ticket `MAINTENANCE_TICKET_WATCH.md` exists, contains `"0.50"`; `result["ticket_file"]` equals its name; log has header + 1 row ending in `WATCH`
  - `test_execute_normal_writes_no_ticket`: no `MAINTENANCE_TICKET_*` in run dir; no `"ticket_file"` key; log row ends in `NORMAL`
  - `test_log_header_written_once`: two executions → 3 lines, first starts with `timestamp`
- [ ] **Step 2: Run** `python -m pytest tests/test_actions.py -v`. Code exists, so expect PASS; if any fails, use systematic-debugging and fix `actions.py`.
- [ ] **Step 3: Add plain-language comments** to `actions.py` (why `>=`, why severity ≥ 3, what "acting" means). Re-run tests: PASS.
- [ ] **Step 4: Write `docs/action_rules.md`**: table of the three levels for a maintenance team; why 0.30 (a false alarm costs only an inspection, so warn early) and 0.70 (stopping a machine is expensive, so stop only when fairly sure *and* severe); what "acts" means (ticket, log, n8n e-mail).
- [ ] **Step 5: Full suite** `python -m pytest`: all pass. Commit `"Test and document the Action Officer"`.

### Task 2: n8n workflow (Sana builds; Claude guides)

**Files:** Create `n8n/sensor_workflow.json`, `results/screenshots/n8n/*.png`; modify `n8n/README.md`.

- [ ] **Step 1:** Terminal 1: `KNIME_MODE=simulate python api.py`; check `curl localhost:5000/health` → `{"status":"ok"}`. Check `curl -X POST` with the light-mode body for 0E and 4E returns JSON with `action.level`.
- [ ] **Step 2:** Terminal 2: `npx n8n`; Sana opens http://localhost:5678 and builds the 8 nodes of docs/07 §7.3 (body adds `"offline": true`), following click-by-click instructions from Claude.
- [ ] **Step 3:** Gmail credential (Sign in with Google, personal Gmail). Execute with 0E → NORMAL log node green; 4E → expected CRITICAL and e-mail. If 4E is not CRITICAL in simulate mode, record the level shown and test the Gmail branch by temporarily pinning data, noted honestly in README.
- [ ] **Step 4:** Screenshots: canvas, NORMAL execution, CRITICAL execution, e-mail → `results/screenshots/n8n/`. Export workflow → `n8n/sensor_workflow.json`. Verify the JSON contains no credential secrets (`grep -i "token\|secret"`).
- [ ] **Step 5:** Update `n8n/README.md` (how to run, light mode labelled SIMULATED). Commit `"n8n workflow and light-mode screenshots"`.

### Task 3: Cross-check, results table and charts

**Files:** Create `docs/cross_check.md`, `results/results_table.xlsx`, `results/charts/anomaly_rate_by_level.png`, `results/charts/decision_vs_true_level.png`, `tools/make_results.py`.

- [ ] **Step 1:** Cross-check: if `data/raw/0E.csv` exists, compare 5 windows of `shared/features_level_0.csv` with `reference_python/` on the same file (rms, amp_1x; abs and % difference). If not, write `docs/cross_check.md` with the method and `[PENDING: 0E.csv download — Sana]`.
- [ ] **Step 2:** `tools/make_results.py`: reads `results/final_runs/batch_results.md` if present; otherwise writes the table with rows 0E–4E, columns `file, true_level, zscore_anomaly_rate, fft_anomaly_rate, p_unbalanced, severity, action`, cells `PENDING`, and charts with a "PENDING: final runs (Divisha)" placeholder. Run it; files exist.
- [ ] **Step 3:** Commit `"Results table, charts and cross-check (with pending gaps)"`.

### Task 4: Final report

**Files:** Create `report/Sensor_Agentic_Workflow_Report.docx`, `report/Sensor_Agentic_Workflow_Report.pdf`, `report/viva_sheet.md`.

- [ ] **Step 1:** Build the report from docs/11 sections, using: Divisha's sections (`docs/divisha/` / her report notes), Archit's (`docs/archit_report_sections.md`, `docs/strategy_justification.md`, `docs/validation.md`), Sana's own (Introduction, Objectives from docs/09, Decision and actions from `docs/action_rules.md`, Automation, Results, Discussion, Superpowers use from every `docs/superpowers/`, Limitations from docs/10, Conclusion, References, Appendices). Every missing number: `[PENDING: … — from …]`, highlighted.
- [ ] **Step 2:** Convert to PDF (LibreOffice `soffice --headless --convert-to pdf` if available; else note PENDING). Open-check: page count > 0, all headings present.
- [ ] **Step 3:** `report/viva_sheet.md`: one page from docs/10 plus Sana's viva points (Part 6.6). Commit `"Final report draft with marked gaps"`.

### Task 5: Verify, review, push

- [ ] **Step 1:** verification-before-completion: `python -m pytest` output saved; list of PENDING gaps.
- [ ] **Step 2:** requesting-code-review on the branch; save to `docs/superpowers/reviews/2026-12-08-sana-actions-automation-review.md`.
- [ ] **Step 3:** `git push` (after Sana confirms).
