#!/usr/bin/env bash
# build_report.sh: build the group report as a Word file.
#
# Run from the project folder:   bash report/build_report.sh
# Output:                        report/Sensor_Agentic_Workflow_Report.docx
#
# The text is report/report.md (one master file, impersonal past tense). The look
# (Times New Roman 12 pt, blue headings, grey italic captions, Consolas commands,
# 1-inch margins, page numbers) comes from the style template report/reference.docx,
# which tools/report_tools.py makes in the style of the sample report.
# The build stops if the text still contains "PENDING" or refers to a missing image.
# The PDF is exported from this .docx with Microsoft Word (see report/README.md).
set -euo pipefail

PY=${PYTHON:-.venv/bin/python}
SRC=report/report.md
TMP=report/.report_numbered.md
REF=report/reference.docx
OUT=report/Sensor_Agentic_Workflow_Report.docx

"$PY" -m tools.report_tools reference "$REF"           # 1. style template
"$PY" -m tools.report_tools prepare "$SRC" "$TMP"      # 2. checks + "Figure N:" captions
pandoc "$TMP" --from markdown --reference-doc "$REF" --resource-path=. -o "$OUT"   # 3. Word
echo "written $OUT ($(grep -c '!\[Figure' "$TMP") figures, 0 PENDING)"
