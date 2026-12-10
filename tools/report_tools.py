"""
report_tools.py
===============
Small helpers used by report/build_report.sh to build the group report.

    number_figures(md)       adds "Figure 1: ", "Figure 2: ", ... to every image caption
    find_pending(text)       lists every line that still contains PENDING (a gap)
    missing_images(md, root) lists image files the report refers to that do not exist
    make_reference_docx(p)   writes the Word style template that pandoc copies its look from
                             (styled like the sample report: Times New Roman 12 pt, blue headings,
                             grey italic centred captions, Consolas for commands, 1-inch margins,
                             page number in the footer)

Only the Python standard library is used: a .docx file is a ZIP of XML files, so the template
is made by taking pandoc's default template and replacing a few XML pieces.

    prepare(src, out, root)  checks for gaps and missing images, then writes the numbered copy

Run:  python -m tools.report_tools reference report/reference.docx
      python -m tools.report_tools prepare report/report.md report/.report_numbered.md
"""

import re
import subprocess
import sys
import zipfile
from pathlib import Path

# An image in Markdown: ![caption](path) followed by optional {attributes}.
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")


def number_figures(md):
    """Put "Figure N: " in front of each non-empty caption, counting in document order."""
    count = 0

    def add_number(match):
        nonlocal count
        caption, path = match.group(1), match.group(2)
        if not caption or caption.startswith("Figure "):
            return match.group(0)          # decorative image, or already numbered: leave it
        count += 1
        return f"![Figure {count}: {caption}]({path})"

    return IMAGE.sub(add_number, md)


def find_pending(text):
    """Every line that still has a PENDING gap (also inside tables and code)."""
    return [line for line in text.splitlines() if "PENDING" in line]


def missing_images(md, root):
    """Image paths in the Markdown that do not exist (pandoc would silently drop them)."""
    return [path for _, path in IMAGE.findall(md) if not (Path(root) / path).is_file()]


def prepare(source, out, root):
    """Build step: refuse a report with PENDING gaps or missing images, else write it with numbered figures."""
    md = Path(source).read_text(encoding="utf-8")
    problems = [f"PENDING: {line.strip()}" for line in find_pending(md)]
    problems += [f"missing image: {path}" for path in missing_images(md, root)]
    if problems:
        raise SystemExit("Report not built:\n" + "\n".join(problems))
    Path(out).write_text(number_figures(md), encoding="utf-8")


# ---------------------------------------------------------------------------
# Word style template
# ---------------------------------------------------------------------------
BLUE, GREY, BODY_FONT, CODE_FONT = "2E74B5", "555555", "Times New Roman", "Consolas"


def _fonts(name):
    return f'<w:rFonts w:ascii="{name}" w:hAnsi="{name}" w:eastAsia="{name}" w:cs="{name}"/>'


def _heading(level, size):
    return (
        f'<w:style w:type="paragraph" w:styleId="Heading{level}"><w:name w:val="heading {level}"/>'
        '<w:basedOn w:val="Normal"/><w:next w:val="BodyText"/><w:uiPriority w:val="9"/><w:qFormat/>'
        f'<w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="{360 if level == 1 else 240}" w:after="120"/>'
        f'<w:outlineLvl w:val="{level - 1}"/></w:pPr>'
        f'<w:rPr>{_fonts(BODY_FONT)}<w:b/><w:color w:val="{BLUE}"/><w:sz w:val="{size}"/>'
        f'<w:szCs w:val="{size}"/></w:rPr></w:style>'
    )


def _paragraph_style(style_id, name, ppr, rpr):
    return (f'<w:style w:type="paragraph" w:customStyle="1" w:styleId="{style_id}"><w:name w:val="{name}"/>'
            f'<w:basedOn w:val="Normal"/><w:qFormat/><w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')


CENTRE = '<w:jc w:val="center"/>'
NEW_STYLES = {
    "Heading1": _heading(1, 32),
    "Heading2": _heading(2, 26),
    "Heading3": _heading(3, 24),
    "ImageCaption": _paragraph_style(
        "ImageCaption", "Image Caption", f'<w:spacing w:before="60" w:after="300"/>{CENTRE}',
        f'<w:i/><w:color w:val="{GREY}"/><w:sz w:val="22"/>'),
    "Figure": _paragraph_style("Figure", "Figure", f"<w:keepNext/>{CENTRE}", ""),
    "CaptionedFigure": _paragraph_style("CaptionedFigure", "Captioned Figure", f"<w:keepNext/>{CENTRE}", ""),
    "VerbatimChar": (
        '<w:style w:type="character" w:customStyle="1" w:styleId="VerbatimChar"><w:name w:val="Verbatim Char"/>'
        f'<w:rPr>{_fonts(CODE_FONT)}<w:sz w:val="20"/></w:rPr></w:style>'),
    "Table": (
        '<w:style w:type="table" w:default="1" w:styleId="Table"><w:name w:val="Table"/>'
        '<w:basedOn w:val="TableNormal"/><w:qFormat/>'
        '<w:pPr><w:spacing w:before="20" w:after="20"/></w:pPr><w:rPr><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>'
        '<w:tblPr><w:tblBorders>'
        + "".join(f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="999999"/>'
                  for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
        + '</w:tblBorders><w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="100" w:type="dxa"/>'
        '<w:bottom w:w="40" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/></w:rPr><w:tcPr><w:shd w:val="clear" w:color="auto" '
        'w:fill="DEEAF6"/></w:tcPr></w:tblStylePr></w:style>'),
}
TITLE_STYLES = (
    _paragraph_style("ReportTitle", "Report Title", f'<w:spacing w:before="1200" w:after="120"/>{CENTRE}',
                     '<w:b/><w:caps/><w:sz w:val="36"/><w:szCs w:val="36"/>')
    + _paragraph_style("ReportSubtitle", "Report Subtitle", f'<w:spacing w:after="480"/>{CENTRE}',
                       '<w:i/><w:sz w:val="28"/><w:szCs w:val="28"/>')
    + _paragraph_style("TitleLine", "Title Line", f'<w:spacing w:after="120"/>{CENTRE}', "")
)
FOOTER = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    f'<w:p><w:pPr>{CENTRE}</w:pPr><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
    '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
    '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r>'
    '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'
)
SECTION = (  # A4 page, 1-inch (1440 twips) margins, footer with the page number
    '<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter1"/>'
    '<w:pgSz w:w="11906" w:h="16838"/>'
    '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/>'
    '</w:sectPr>'
)


def _restyle(styles):
    defaults = (f'<w:docDefaults><w:rPrDefault><w:rPr>{_fonts(BODY_FONT)}<w:sz w:val="24"/><w:szCs w:val="24"/>'
                '<w:lang w:val="en-GB"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120"/>'
                '</w:pPr></w:pPrDefault></w:docDefaults>')
    styles = re.sub(r"<w:docDefaults>.*?</w:docDefaults>", defaults, styles, flags=re.S)
    for style_id, xml in NEW_STYLES.items():
        styles = re.sub(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % style_id,
                        lambda _m, xml=xml: xml, styles, count=1, flags=re.S)
    return styles.replace("</w:styles>", TITLE_STYLES + "</w:styles>")


def make_reference_docx(path):
    """Write the style template: pandoc's default template with the sample report's look."""
    default = subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"],
                             check=True, capture_output=True).stdout
    source = Path(path).with_suffix(".pandoc-default.docx")
    source.write_bytes(default)
    with zipfile.ZipFile(source) as old, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as new:
        for item in old.infolist():
            data = old.read(item.filename)
            if item.filename == "word/styles.xml":
                data = _restyle(data.decode("utf-8")).encode("utf-8")
            elif item.filename == "word/document.xml":
                data = re.sub(r"<w:sectPr>.*?</w:sectPr>", SECTION, data.decode("utf-8"), flags=re.S).encode("utf-8")
            elif item.filename == "word/_rels/document.xml.rels":
                data = data.decode("utf-8").replace(
                    "</Relationships>",
                    '<Relationship Id="rIdFooter1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                    'relationships/footer" Target="footer1.xml"/></Relationships>').encode("utf-8")
            elif item.filename == "[Content_Types].xml":
                data = data.decode("utf-8").replace(
                    "</Types>",
                    '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-'
                    'officedocument.wordprocessingml.footer+xml"/></Types>').encode("utf-8")
            new.writestr(item, data)
        new.writestr("word/footer1.xml", FOOTER)
    source.unlink()


if __name__ == "__main__":
    if sys.argv[1:2] == ["reference"]:          # python -m tools.report_tools reference OUT.docx
        make_reference_docx(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["prepare"]:          # python -m tools.report_tools prepare IN.md OUT.md
        prepare(Path(sys.argv[2]), Path(sys.argv[3]), Path("."))
