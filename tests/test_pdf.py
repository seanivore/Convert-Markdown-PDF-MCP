"""Converter tests: every supported block reaches the PDF."""

from pathlib import Path

import pytest
from pypdf import PdfReader

from md_pdf_mcp import MDPDFError, convert_markdown_to_pdf

FIXTURE = Path(__file__).parent / "fixtures" / "sample.md"


def pdf_text(path: Path) -> str:
    return " ".join(page.extract_text() for page in PdfReader(path).pages)


@pytest.mark.parametrize("theme", ["light", "high-contrast"])
def test_sample_renders_every_block(tmp_path, theme):
    out = tmp_path / f"sample-{theme}.pdf"
    convert_markdown_to_pdf(FIXTURE.read_text(encoding="utf-8"), str(out), theme)
    text = pdf_text(out)
    for expected in [
        "Release Notes",                     # h1
        "Tables, ordered lists",             # ordered list item
        "one level down",                    # nested list item
        "Blockquotes get a rule",            # blockquote
        "rendered",                          # table cell
        "Blockquote",                        # table cell
        "a link",                            # link text
        "Steps: 1) open the file :)",        # prose with unbalanced brackets
        'return f"Hello, {name}"',           # code block
        "Heading six",                       # h6
        "R&D",                               # escaped ampersand
    ]:
        assert expected in text, f"missing from PDF: {expected!r}"


def test_link_is_clickable(tmp_path):
    out = tmp_path / "link.pdf"
    convert_markdown_to_pdf("See [the repo](https://example.com/repo).", str(out))
    annots = PdfReader(out).pages[0].get("/Annots") or []
    uris = [a.get_object()["/A"]["/URI"] for a in annots]
    assert "https://example.com/repo" in uris


def test_unknown_theme_raises(tmp_path):
    with pytest.raises(MDPDFError):
        convert_markdown_to_pdf("# Hi", str(tmp_path / "x.pdf"), theme="dark")
