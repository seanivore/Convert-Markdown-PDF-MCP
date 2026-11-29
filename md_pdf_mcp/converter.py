"""Convert Markdown to a styled PDF with ReportLab."""

import html
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree
from xml.sax.saxutils import escape

import markdown
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    HRFlowable,
    Image,
    ListFlowable,
    ListItem,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Table,
    TableStyle,
)

from .vscode_styles import THEME_COLORS, em_to_pt, get_vscode_stylesheet

MARGIN = 72
CONTENT_WIDTH = A4[0] - 2 * MARGIN
XML_ENTITIES = {"amp", "lt", "gt", "quot", "apos"}


class MDPDFError(Exception):
    """Base exception for MD-PDF-MCP"""


class InvalidMarkdownError(MDPDFError):
    """Raised when markdown cannot be parsed"""


class PDFGenerationError(MDPDFError):
    """Raised when PDF generation fails"""


class ImageError(MDPDFError):
    """Raised when image processing fails"""


def warn(message: str) -> None:
    # stdout carries the MCP protocol, so warnings go to stderr.
    print(f"md-pdf-mcp: {message}", file=sys.stderr)


def is_url(path: str) -> bool:
    try:
        result = urlparse(path)
        return all([result.scheme, result.netloc])
    except ValueError:
        return False


def download_image(url: str, temp_dir: str) -> str:
    try:
        filename = os.path.join(temp_dir, os.path.basename(urlparse(url).path) or "image")
        urllib.request.urlretrieve(url, filename)
        return filename
    except (urllib.error.URLError, OSError) as e:
        raise ImageError(f"Failed to download image {url}: {e}")


def get_image_size(image_path: str, max_width: float) -> tuple[float, float]:
    try:
        with PILImage.open(image_path) as img:
            width, height = img.size
    except Exception as e:
        raise ImageError(f"Failed to process image {image_path}: {e}")
    if width <= max_width:
        return width, height
    return max_width, height * max_width / width


def to_xml(html_text: str) -> str:
    """Replace HTML named entities that XML doesn't know (like &nbsp;) with characters."""
    def replace(match: re.Match) -> str:
        name = match.group(1)
        return match.group(0) if name in XML_ENTITIES else escape(html.unescape(match.group(0)))
    return re.sub(r"&([A-Za-z][A-Za-z0-9]*);", replace, html_text)


def inline(element, link_color: str) -> str:
    """Render an element's inline content as ReportLab paragraph markup."""
    parts = [escape(element.text or "")]
    for child in element:
        if child.tag in ("ul", "ol"):
            parts.append(escape(child.tail or ""))
            continue
        inner = inline(child, link_color)
        if child.tag in ("strong", "b"):
            parts.append(f"<b>{inner}</b>")
        elif child.tag in ("em", "i"):
            parts.append(f"<i>{inner}</i>")
        elif child.tag == "code":
            parts.append(f'<font face="Courier">{inner}</font>')
        elif child.tag in ("del", "s"):
            parts.append(f"<strike>{inner}</strike>")
        elif child.tag == "sup":
            parts.append(f"<super>{inner}</super>")
        elif child.tag == "a":
            href = escape(child.get("href", ""), {'"': "&quot;"})
            parts.append(f'<a href="{href}" color="{link_color}"><u>{inner}</u></a>' if href else inner)
        elif child.tag == "br":
            parts.append("<br/>")
        elif child.tag == "img":
            alt = child.get("alt", "")
            parts.append(escape(f"[{alt}]") if alt else "")
        else:
            parts.append(inner)
        parts.append(escape(child.tail or ""))
    return "".join(parts).strip()


class Renderer:
    def __init__(self, theme: str, temp_dir: str):
        self.styles = get_vscode_stylesheet(theme)
        self.colors = THEME_COLORS[theme]
        self.link_color = self.colors["link"].hexval().replace("0x", "#")
        self.temp_dir = temp_dir

    def blocks(self, parent, width: float = CONTENT_WIDTH, body_style: str = "Body") -> list:
        flowables = []
        for element in parent:
            flowables.extend(self.block(element, width, body_style))
        return flowables

    def paragraph(self, element, style: str) -> list:
        text = inline(element, self.link_color)
        return [Paragraph(text, self.styles[style])] if text else []

    def block(self, element, width: float, body_style: str) -> list:
        tag = element.tag
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            return self.paragraph(element, f"Heading{tag[1]}")
        if tag == "p":
            children = list(element)
            if len(children) == 1 and children[0].tag == "img" and not (element.text or "").strip():
                return self.image(children[0], width)
            return self.paragraph(element, body_style)
        if tag in ("ul", "ol"):
            return [self.list(element, width)]
        if tag == "pre":
            code = element.find("code")
            text = "".join((code if code is not None else element).itertext()).rstrip("\n")
            block = Table([[Preformatted(text, self.styles["Code"])]], colWidths=[width])
            block.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, 0), self.colors["pre_background"]),
                ("BOX", (0, 0), (0, 0), 1, self.colors["widget_border"]),
                ("LEFTPADDING", (0, 0), (0, 0), 9),
                ("RIGHTPADDING", (0, 0), (0, 0), 9),
                ("TOPPADDING", (0, 0), (0, 0), 9),
                ("BOTTOMPADDING", (0, 0), (0, 0), 9),
            ]))
            block.spaceBefore = em_to_pt(0.3)
            block.spaceAfter = em_to_pt(1.0)
            return [block]
        if tag == "blockquote":
            inner = self.blocks(element, width - em_to_pt(1.2), "Blockquote")
            table = Table([[inner]], colWidths=[width])
            table.setStyle(TableStyle([
                ("LINEBEFORE", (0, 0), (0, 0), 2, self.colors["quote_border"]),
                ("LEFTPADDING", (0, 0), (0, 0), em_to_pt(0.8)),
                ("TOPPADDING", (0, 0), (0, 0), 0),
                ("BOTTOMPADDING", (0, 0), (0, 0), 0),
            ]))
            table.spaceAfter = em_to_pt(0.8)
            return [table]
        if tag == "table":
            return [self.table(element, width)]
        if tag == "hr":
            return [HRFlowable(width="100%", thickness=0.5, color=self.colors["table_border"],
                               spaceBefore=em_to_pt(0.5), spaceAfter=em_to_pt(1.0))]
        if tag == "img":
            return self.image(element, width)
        if tag == "dl":
            out = []
            for child in element:
                style = "Strong" if child.tag == "dt" else "ListItem"
                out.extend(self.paragraph(child, style))
            return out
        if tag in ("div", "section"):
            return self.blocks(element, width, body_style)
        # Anything else still renders as text, so content is never dropped silently.
        return self.paragraph(element, body_style)

    def list(self, element, width: float) -> ListFlowable:
        ordered = element.tag == "ol"
        items = []
        for li in element.findall("li"):
            content = []
            block_children = [c for c in li if c.tag in ("p", "ul", "ol", "pre", "blockquote", "table")]
            if block_children and any(c.tag == "p" for c in block_children):
                content.extend(self.blocks(li, width - em_to_pt(1.5), "ListItem"))
            else:
                text = inline(li, self.link_color)
                if text:
                    content.append(Paragraph(text, self.styles["ListItem"]))
                for nested in li:
                    if nested.tag in ("ul", "ol"):
                        content.append(self.list(nested, width - em_to_pt(1.5)))
            if content:
                items.append(ListItem(content))
        kwargs = {"bulletType": "1", "bulletFormat": "%s."} if ordered else {"bulletType": "bullet", "start": "•"}
        if ordered and element.get("start"):
            kwargs["start"] = element.get("start")
        return ListFlowable(
            items,
            leftIndent=em_to_pt(1.5),
            bulletFontName="BerninoSans",
            bulletFontSize=self.styles["ListItem"].fontSize,
            spaceAfter=em_to_pt(0.6),
            **kwargs,
        )

    def table(self, element, width: float) -> Table:
        rows, header_rows = [], 0
        for tr in element.iter("tr"):
            cells = [c for c in tr if c.tag in ("th", "td")]
            if cells and all(c.tag == "th" for c in cells) and len(rows) == header_rows:
                header_rows += 1
                rows.append([Paragraph(inline(c, self.link_color), self.styles["TableHeader"]) for c in cells])
            else:
                rows.append([Paragraph(inline(c, self.link_color), self.styles["TableCell"]) for c in cells])
        columns = max((len(r) for r in rows), default=1)
        for row in rows:
            row.extend([""] * (columns - len(row)))
        table = Table(rows, colWidths=[width / columns] * columns, repeatRows=header_rows)
        style = [
            ("GRID", (0, 0), (-1, -1), 0.5, self.colors["table_border"]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
        if header_rows:
            style.append(("BACKGROUND", (0, 0), (-1, header_rows - 1), self.colors["table_header_background"]))
        table.setStyle(TableStyle(style))
        table.spaceAfter = em_to_pt(1.0)
        return table

    def image(self, element, width: float) -> list:
        src = element.get("src")
        if not src:
            return []
        try:
            if is_url(src):
                src = download_image(src, self.temp_dir)
            w, h = get_image_size(src, width)
            return [Image(src, width=w, height=h)]
        except ImageError as e:
            warn(str(e))
            return []


def convert_markdown_to_pdf(markdown_text: str, output_path: str, theme: str = "light") -> None:
    """Convert Markdown text to a PDF at output_path. Raises MDPDFError on failure."""
    if theme not in THEME_COLORS:
        raise MDPDFError(f"Unknown theme '{theme}'. Use one of: {', '.join(THEME_COLORS)}")
    try:
        body = markdown.markdown(markdown_text, extensions=["extra", "sane_lists"], output_format="xhtml")
        root = ElementTree.fromstring(f"<root>{to_xml(body)}</root>")
    except Exception as e:
        raise InvalidMarkdownError(f"Failed to parse markdown: {e}")
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            flowables = Renderer(theme, temp_dir).blocks(root)
            doc = SimpleDocTemplate(
                output_path,
                pagesize=A4,
                leftMargin=MARGIN,
                rightMargin=MARGIN,
                topMargin=MARGIN,
                bottomMargin=MARGIN,
            )
            doc.build(flowables)
    except MDPDFError:
        raise
    except Exception as e:
        raise PDFGenerationError(f"Failed to generate PDF: {e}")
