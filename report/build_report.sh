#!/usr/bin/env bash
# build_report.sh: put the group report together and convert it to Word.
#
# Run from the project folder:   bash report/build_report.sh
# Output:                        report/Sensor_Agentic_Workflow_Report.docx
#
# The report follows docs/11_REPORT_TEMPLATE.md. Each member's sections are taken
# from their own files, unchanged, so a fix in a member's file reaches the report:
#   Divisha : docs/divisha/report_sections.md   (dataset, windowing + FFT, severity model)
#   Archit  : docs/archit_report_sections.md     (architecture, strategy, states, agents)
#   Sana    : report/sections/*.md               (front page, intro, decision, results, ...)
# Every "[PENDING: ...]" is highlighted in yellow in Word, so no gap can be missed.
set -euo pipefail

DIV=docs/divisha/report_sections.md
ARC=docs/archit_report_sections.md
S=report/sections
OUT=report/Sensor_Agentic_Workflow_Report.docx
TMP=report/.report_full.md

# lines_between FILE START END: print a file from the line matching START up to
# (not including) the line matching END, dropping the START heading itself.
lines_between() { awk -v s="$2" -v e="$3" '$0 ~ s {on=1; next} e != "" && $0 ~ e {on=0} on' "$1"; }

{
  cat "$S/00_front.md"
  echo; echo "# 3. Dataset"; echo
  lines_between "$DIV" '^## [(]a[)] Dataset' '^---$'
  echo; echo "# 4. Data understanding"; echo
  echo "The speed and data-quality findings are given in section 3; the growth of the 1x amplitude with the"
  echo "unbalance level and of the RMS with the speed is shown in section 6.1 (\"What the features showed\")."
  echo
  echo "[PENDING: states.png and the spectrum comparison figure from a final run, with two sentences each — Divisha]"
  echo; echo "# 5. System architecture"; echo
  echo "![Architecture of the agentic workflow](docs/architecture/agentic-sensor-data-workflow.png){width=100%}"
  echo
  lines_between "$ARC" '^## Architecture' '^## Strategy'
  echo "[PENDING: screenshots of the three KNIME workflows — Divisha (01, 03) and Archit (02)]"
  echo; echo "# 6. Methodology"; echo
  echo "## 6.1 Windowing and features"; echo
  lines_between "$DIV" '^## [(]b[)] Windowing' '^---$'
  echo; echo "## 6.2 Operating states"; echo
  lines_between "$ARC" '^## Speed states' '^## Agents'
  echo; echo "## 6.3 Strategy selection"; echo
  lines_between "$ARC" '^## Strategy' '^## Speed states'
  echo
  lines_between docs/strategy_justification.md '^# Strategy justification' '^## Independent'
  echo; echo "## 6.4 Agents and the Jev decision model"; echo
  lines_between "$ARC" '^## Agents and Jev' ''
  echo; echo "## 6.5 Severity model"; echo
  lines_between "$DIV" '^## [(]c[)] Severity model' ''
  echo
  cat "$S/50_sana_decision_automation.md"
  echo; echo "# 7. Results"; echo
  cat "$S/60_sana_results_discussion.md"
  echo
  cat "$S/65_sana_automation.md"
  echo
  cat "$S/70_sana_discussion_end.md"
  echo
  cat "$S/90_references_appendices.md"
} | sed 's/\[PENDING\([^]]*\)\]/[[PENDING\1]]{.mark}/g' > "$TMP"

pandoc "$TMP" --from markdown --toc --toc-depth=2 --resource-path=. -o "$OUT"
echo "written $OUT ($(grep -o 'PENDING' "$TMP" | wc -l) PENDING gaps highlighted)"
