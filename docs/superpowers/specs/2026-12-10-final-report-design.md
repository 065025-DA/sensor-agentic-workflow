# Final group report: design (approved 10 Dec 2026)

## Intent
Finish the group report for submission: same content as the team's sections, restyled to match
the sample report `Docker_Project_Report_FrappeHRMS.docx` (Sana's Downloads), with every PENDING
gap filled from real results, exported as .docx and .pdf.

## Goals
- Centred title block: bold capitals title, italic subtitle, then "Submitted for: Fraud Analytics and
  Anomaly Detection", "Submitted to: Prof. Ashok Harnal", "Group 6: Sana Anand (065046), Divisha Agarwal
  (065025), Archit Mathur (065012)", "GitHub: https://github.com/065025-DA/sensor-agentic-workflow".
- Numbered sections with blue headings (#2E74B5), sub-sections like 6.1:
  1 Objective · 2 The Project at a Glance (one plain-language paragraph) · 3 Dataset · 4 Architecture ·
  5 KNIME features · 6 Strategy and agents · 7 Severity model · 8 Decision and action · 9 Results ·
  10 n8n automation · 11 Use of Superpowers · 12 Discussion and limitations · 13 Summary of Commands Used ·
  14 Conclusion · References · Appendix A – FFT code explained line by line (from docs/04_FFT_EXPLAINED.md;
  the brief requires it). No other appendices.
- "Use of Superpowers": the skills each member (Divisha, Archit, Sana) used, with their spec, plan,
  test and review files in docs/superpowers/ as evidence, and 1-2 Superpowers screenshots as figures.
- A screenshot as evidence after each step, centred italic grey (#555555) caption "Figure N: ...",
  using results/screenshots/ (KNIME, laptop real n8n demo, Divisha's college run), results/figures/,
  results/charts/ and 1-2 Superpowers screenshots.
- "Troubleshooting Note" sub-sections for real problems: stray Enter in manual mode, KNIME paths under
  WSL, college e-mail blocked by the firewall, batch stopping after 2E, Jev's rejected health answer.
- Times New Roman 12 pt, commands in Consolas, 1-inch margins, page numbers in the footer.
- Impersonal past tense, no "we".
- Zero PENDING. The score is labelled "Heuristic unbalance score" (Jev rule fallback on the college PC);
  Archit's live Jev run is reported as giving the same CRITICAL decision for 3E.

## Non-goals
- Changing Divisha's or Archit's own section files (their text is edited into the master copy only).
- New experiments or new results.

## Approaches
1. **One master Markdown file + pandoc with a style template copied from the sample (chosen).** Keeps
   the existing pandoc pipeline, text stays reviewable in git, styling lives in one reference.docx.
2. Keep assembling from members' files with awk: cannot restyle or fill their gaps without editing
   their files; rejected.
3. Write the document with docx-js: full control but a large script nobody on the team can explain;
   rejected.

## Build
`report/report.md` → `report/build_report.sh` → pandoc `--reference-doc report/reference.docx`
→ small python-docx post-step (title block, captions, table style) → `report/Sensor_Agentic_Workflow_Report.docx`;
PDF exported by Word (COM) on Windows. A check fails the build if "PENDING" remains.
