# Archit — Superpowers screenshot evidence

Date: 7 December 2026. Branch: `archit-analysis-agents`.

These are the intended filenames for screenshots taken from Archit's real Codespaces session. The screenshots must be uploaded separately; this index does not assert they are already present. Browser chrome was cropped for privacy; the remaining screenshot content is unchanged.

| Screenshot filename | What it demonstrates |
|---|---|
| 01_specification.webp | Codex reports the initial repository review, 16 passing tests and an uncommitted specification. |
| 02_implementation_plan.webp | Codex reports the plan and protected-file boundaries; implementation was pending. |
| 03_test_driven_development.webp | Codex explicitly reports using executing-plans and test-driven-development and confirms regressions failed before fixes and then passed. |
| 04_review_83_tests_and_push.webp | Codex reports 83 passing tests, review record, stubbed offline smoke checks, remaining integration limitations and successful push. |
| 05_architecture_commit.webp | Codex reports SVG and PNG creation and architecture commit; this is supporting project evidence rather than proof of a specific Superpowers skill. |

The first two screenshots show outputs, not explicit skill invocation. The review screenshot reports results rather than showing the raw pytest transcript. Live KNIME batch, Jev, crewAI, n8n and Windows locking remain unverified by these screenshots.

## Committed supporting records

- [Specification](../specs/2026-12-07-sensor-workflow-integration-design.md)
- [Plan](../plans/2026-12-07-sensor-workflow-integration.md)
- [Review and test evidence](../reviews/2026-12-07-sensor-workflow-integration-review.md)
- [Implementation commit](https://github.com/065025-DA/sensor-agentic-workflow/commit/f8c284289bf2c1a042194a1987b6fa64a019c873)
- [Architecture commit](https://github.com/065025-DA/sensor-agentic-workflow/commit/81eb137ea1166f282cd021ce9d68a30140eaa4eb)

---

# Sana — Superpowers screenshot evidence

Date: 8 December 2026. Branch: `sana-actions-automation`. Taken from Sana's Claude Code session.

| Screenshot filename | What it demonstrates |
|---|---|
| sana_01_brainstorming_design_and_writing_plans.png | After brainstorming, the design was written to `docs/superpowers/specs/2026-12-08-sana-actions-automation-design.md` and committed; the `superpowers:writing-plans` skill is then shown being loaded. |
| sana_02_plan_and_execution_choice.png | The finished 5-task plan (test-first Action Officer, n8n, cross-check and results, report, final checks) and the choice between native and subagent-driven execution. |
