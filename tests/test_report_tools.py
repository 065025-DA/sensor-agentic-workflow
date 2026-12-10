"""Tests for tools/report_tools.py (the helpers that build the group report)."""
import re
import shutil
import zipfile

import pytest

from tools import report_tools as rt


# ---- figure numbering ------------------------------------------------------

def test_figures_are_numbered_in_order():
    md = "![First](a.png)\ntext\n![Second](b.png){width=80%}\n![Third](c.png)"
    out = rt.number_figures(md)
    assert "![Figure 1: First](a.png)" in out
    assert "![Figure 2: Second](b.png){width=80%}" in out
    assert "![Figure 3: Third](c.png)" in out


def test_image_without_caption_is_not_numbered():
    out = rt.number_figures("![](logo.png)\n![Chart](c.png)")
    assert "![](logo.png)" in out
    assert "![Figure 1: Chart](c.png)" in out


def test_existing_figure_label_is_not_doubled():
    out = rt.number_figures("![Figure 7: Old](a.png)\n![New](b.png)")
    assert "Figure 7: Figure" not in out
    assert "![Figure 1: New](b.png)" in out


# ---- gap and image checks --------------------------------------------------

def test_pending_is_found_inside_a_table_row():
    text = "| 0E | NORMAL |\n| 1E | [PENDING] |\nok"
    assert rt.find_pending(text) == ["| 1E | [PENDING] |"]


def test_no_pending_gives_empty_list():
    assert rt.find_pending("all filled") == []


def test_missing_image_is_named(tmp_path):
    (tmp_path / "here.png").write_bytes(b"x")
    md = "![A](here.png)\n![B](gone.png){width=50%}"
    assert rt.missing_images(md, tmp_path) == ["gone.png"]


# ---- style template ---------------------------------------------------------

@pytest.fixture(scope="module")
def reference(tmp_path_factory):
    if shutil.which("pandoc") is None:
        pytest.skip("pandoc is not installed")
    path = tmp_path_factory.mktemp("ref") / "reference.docx"
    rt.make_reference_docx(path)
    with zipfile.ZipFile(path) as z:
        return {name: z.read(name).decode("utf-8") for name in z.namelist() if name.endswith((".xml", ".rels"))}


def style(styles_xml, style_id):
    match = re.search(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % style_id, styles_xml, re.S)
    assert match, f"style {style_id} missing"
    return match.group(0)


def test_body_text_is_times_new_roman_12(reference):
    defaults = re.search(r"<w:docDefaults>.*?</w:docDefaults>", reference["word/styles.xml"], re.S).group(0)
    assert 'w:ascii="Times New Roman"' in defaults
    assert '<w:sz w:val="24"' in defaults


def test_headings_are_blue(reference):
    for level in (1, 2, 3):
        assert 'w:val="2E74B5"' in style(reference["word/styles.xml"], f"Heading{level}")


def test_captions_are_centred_italic_grey(reference):
    caption = style(reference["word/styles.xml"], "ImageCaption")
    assert "<w:i/>" in caption and 'w:val="555555"' in caption and '<w:jc w:val="center"/>' in caption


def test_code_uses_consolas(reference):
    assert 'w:ascii="Consolas"' in style(reference["word/styles.xml"], "VerbatimChar")


def test_title_block_styles_exist(reference):
    for name in ("Report Title", "Report Subtitle", "Title Line"):
        assert f'<w:name w:val="{name}"/>' in reference["word/styles.xml"]


def test_tables_have_borders(reference):
    assert "<w:tblBorders>" in style(reference["word/styles.xml"], "Table")


def test_one_inch_margins_and_page_number_footer(reference):
    document = reference["word/document.xml"]
    assert re.search(r'<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"', document)
    assert "<w:footerReference" in document
    assert "PAGE" in reference["word/footer1.xml"]


# ---- prepare: the build step that combines the checks ----------------------

def test_prepare_numbers_figures_and_writes_the_file(tmp_path):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "report.md").write_text("# 1. Intro\n![Chart](a.png)\n")
    rt.prepare(tmp_path / "report.md", tmp_path / "out.md", tmp_path)
    assert "![Figure 1: Chart](a.png)" in (tmp_path / "out.md").read_text()


def test_prepare_refuses_a_report_with_gaps_or_missing_images(tmp_path):
    (tmp_path / "report.md").write_text("Accuracy [PENDING]\n![Chart](gone.png)\n")
    with pytest.raises(SystemExit, match="(?s)PENDING.*gone.png"):
        rt.prepare(tmp_path / "report.md", tmp_path / "out.md", tmp_path)
    assert not (tmp_path / "out.md").exists()


def test_table_text_is_smaller_than_body_text(reference):
    # 12 pt in narrow table columns broke words ("NORM-AL"); tables use 10 pt.
    assert '<w:sz w:val="20"/>' in style(reference["word/styles.xml"], "Table")
