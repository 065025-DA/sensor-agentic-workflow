# Code review: Sana's part (branch `sana-actions-automation`)

Date: 8 December 2026 · Skill: `superpowers:requesting-code-review` · Reviewer: a fresh Claude Code
reviewer agent (no access to the building session) · Range: `d55aefa..6bec5e9` · Tests at review: 111 passed.

## Verdict
**Ready to merge: with fixes.** No critical issues. The Action Officer logic and tests met the four planned
checks (exact thresholds 0.30 / 0.70, high probability with moderate severity → WATCH, no ticket for NORMAL,
one log header). The n8n export was valid n8n JSON with 8 correctly wired boxes and no personal data. Every
number in the report traced to a repository source.

## Strengths noted by the reviewer
- `src/actions.py` comments explain *why* each rule exists; behaviour unchanged.
- `tests/test_actions.py` redirects the action log to a temporary folder, so tests never touch `runs/`.
- Both tools keep the logic (testable functions) apart from reading and writing files.
- The 3E validation is honestly labelled as one manual KNIME run, not a final result.

## Findings and what was done

| # | Severity | Finding | Action |
|---|---|---|---|
| 1 | Important | `tools/cross_check.py` crashed when `0E.csv` was missing (planned review focus 5). | **Fixed.** Missing input → PENDING note in `docs/cross_check.md`, never overwriting a real result. Tests `test_missing_0E_writes_pending_doc_instead_of_crashing`, `test_missing_0E_never_overwrites_an_existing_result` failed first, then passed. |
| 2 | Important | `tools/make_results.py` would accept a simulated batch copied into `results/final_runs/`. | **Fixed.** A row is used only if its run folder exists and its agent logs do not say SIMULATED; otherwise "SIMULATED run (not used)" / PENDING. Tests `test_simulated_run_is_not_used_as_a_result`, `test_row_without_its_run_folder_stays_pending` failed first, then passed. |
| 3 | Important | The committed Word report was older than the report sections; PDF and viva sheet not committed. | **Deferred by Sana's decision:** the report is rebuilt (Word + PDF) after the final runs arrive. This review file now exists. |
| 4 | Important | The alert e-mail caption showed a simulated P value without saying so. | **Fixed.** Caption says "light mode, SIMULATED"; simulated P values removed from the automation text. |
| 5 | Minor → fixed | "RMS z-score flagged almost every window" at the severe level overstated the source (sensor 3: 68.9 %). | **Fixed** (a wrong statement in a graded report). |
| 6 | Minor → fixed | Test count "110" outdated. | **Fixed** (115). |
| 7 | Minor → fixed | Wrong comment in `cross_check.py` about which 10 seconds are read. | **Fixed** (Sana must explain every line). |
| 8 | Minor | n8n HTTP body has `"offline": true` and `4E.csv`. | **Kept**; README says to set `"offline": false` on the college computer. Add to the final demo checklist. |
| 9 | Minor | `pct_diff` divides by the Python value (0 would give inf). | **Deferred**: never 0 for RMS, 1x amplitude or speed. |
| 10 | Minor | Screenshots show browser tabs. | **Deferred**: no personal data visible. |

Tests after the fixes: **115 passed** (`python -m pytest -q`).
