"""VS Code Markdown Style Implementation for ReportLab PLATYPUS

This module provides an exact implementation of VS Code's markdown styling for ReportLab's
PLATYPUS (Page Layout and Typography Using Scripts) system.
"""

from reportlab.lib import colors
from reportlab.lib.styles import StyleSheet1, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.colors import Color, HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path

FONT_DIR = Path(__file__).parent / "fonts" / "TTF"

# Font name -> file in FONT_DIR. Paths resolve from the package, so the server
# works from any working directory and from an installed wheel.
FONT_FILES = {
    "BerninaSans-CompressedBold": "Bernina Sans-Compressed Bold.ttf",  # H1
    "BerninoSans-CondensedBold": "Bernino Sans-Condensed Bold.ttf",    # H2
    "BerninoSans-Light": "Bernino Sans-Light.ttf",
    "BerninoSans-LightItalic": "Bernino Sans-Light Italic.ttf",        # H3, italics
    "BerninaSans-CondensedBold": "Bernina Sans-Condensed Bold.ttf",    # H4
    "BerninaSans-Narrow": "Bernina Sans-Narrow Regular.ttf",           # H5, H6
    "BerninoSans": "Bernino Sans-Regular.ttf",                         # body
    "BerninoSans-Bold": "Bernino Sans-Bold.ttf",                       # bold
    "BerninoSans-NarrowExtrabold": "Bernina Sans-Narrow Extrabold.ttf",
}

for _name, _file in FONT_FILES.items():
    pdfmetrics.registerFont(TTFont(_name, str(FONT_DIR / _file)))
    # Each display face maps to itself, so <b> and <i> inside a heading never fail.
    pdfmetrics.registerFontFamily(_name, normal=_name, bold=_name, italic=_name, boldItalic=_name)

# The body family: <b> and <i> in body text switch to the real bold and italic files.
pdfmetrics.registerFontFamily(
    "BerninoSans",
    normal="BerninoSans",
    bold="BerninoSans-Bold",
    italic="BerninoSans-LightItalic",
    boldItalic="BerninoSans-Bold",
)

def px_to_pt(px: float) -> float:
    """Convert pixels to points (1px = 0.75pt)"""
    return px * 0.75

def em_to_pt(em: float, base_size: float = 14) -> float:
    """Convert em to points based on base font size"""
    return em * base_size

# VS Code's exact colors
THEME_COLORS = {
    'light': {
        'text': colors.black,
        'background': colors.white,
        'link': HexColor('#0090f1'),
        'pre_background': Color(30/255, 30/255, 30/255, alpha=0.95),
        'pre_text': Color(220/255, 220/255, 220/255),
        'comment': Color(87/255, 166/255, 74/255),
        'widget_border': Color(0, 0, 0, alpha=0.14),  # Needed for code blocks
        'quote_text': HexColor('#555555'),
        'quote_border': HexColor('#c8c8c8'),
        'table_border': HexColor('#d0d0d0'),
        'table_header_background': HexColor('#f3f3f3'),
    },
    'high-contrast': {
        'text': colors.black,
        'background': colors.white,
        'link': HexColor('#0090f1'),
        'pre_background': colors.black,
        'pre_text': colors.white,
        'comment': Color(87/255, 166/255, 74/255),
        'widget_border': colors.black,  # Needed for code blocks
        'quote_text': colors.black,
        'quote_border': colors.black,
        'table_border': colors.black,
        'table_header_background': HexColor('#e6e6e6'),
    }
}

def get_vscode_stylesheet(theme: str = 'light') -> StyleSheet1:
    """Generate a ReportLab StyleSheet matching VS Code's markdown styling."""
    styles = StyleSheet1()
    colors = THEME_COLORS[theme]

    # Base style for normal document flow
    styles.add(ParagraphStyle(
        name='Body',
        fontName='BerninoSans',
        fontSize=px_to_pt(11),
        leading=em_to_pt(1.2),
        textColor=colors['text'],
        backColor=colors['background'],
        alignment=TA_LEFT,
        spaceAfter=em_to_pt(1.0),
        firstLineIndent=0,
        leftIndent=0,
        rightIndent=0,
        bulletIndent=em_to_pt(0.5),
    ))

    # Regular heading styles - all left aligned
    styles.add(ParagraphStyle(
        name='Heading1',
        parent=styles['Body'],
        fontName='BerninaSans-CompressedBold',
        fontSize=px_to_pt(48),
        leading=em_to_pt(3.0),
        spaceBefore=em_to_pt(0.2),
        spaceAfter=0,
    ))

    # H2 - Role/Bold Text
    styles.add(ParagraphStyle(
        name='Heading2',
        parent=styles['Body'],
        fontName='BerninoSans-CondensedBold',
        fontSize=px_to_pt(16),
        leading=em_to_pt(1.15),
        spaceBefore=em_to_pt(1.2),
        spaceAfter=em_to_pt(0.6),
    ))

    # H3 - Date/Italics
    styles.add(ParagraphStyle(
        name='Heading3',
        parent=styles['Body'],
        fontName='BerninoSans-LightItalic',
        fontSize=px_to_pt(14),
        leading=em_to_pt(1.2),
        spaceBefore=em_to_pt(1.0),
        spaceAfter=em_to_pt(0.5),
    ))

    # H4 - Section Headers
    styles.add(ParagraphStyle(
        name='Heading4',
        parent=styles['Body'],
        fontName='BerninaSans-CondensedBold',
        fontSize=px_to_pt(18),
        leading=em_to_pt(1.2),
        spaceBefore=em_to_pt(1.5),
        spaceAfter=em_to_pt(1.0),
    ))

    # H5 - Now a regular heading
    styles.add(ParagraphStyle(
        name='Heading5',
        parent=styles['Body'],
        fontName='BerninaSans-Narrow',
        fontSize=px_to_pt(14),  # Smaller than H4
        leading=em_to_pt(1.2),
        spaceBefore=em_to_pt(1.0),
        spaceAfter=em_to_pt(0.5),
    ))

    # H6 - same face as H5, a step smaller
    styles.add(ParagraphStyle(
        name='Heading6',
        parent=styles['Heading5'],
        fontSize=px_to_pt(12),
    ))

    # List items
    styles.add(ParagraphStyle(
        name='ListItem',
        parent=styles['Body'],
        spaceBefore=0,
        spaceAfter=em_to_pt(0.3),
    ))

    # Emphasized text (italics)
    styles.add(ParagraphStyle(
        name='Emphasis',
        parent=styles['Body'],
        fontName='BerninoSans-LightItalic',
        textColor=colors['text'],
    ))

    # Strong text (bold)
    styles.add(ParagraphStyle(
        name='Strong',
        parent=styles['Body'],
        fontName='BerninoSans-Bold',
        textColor=colors['text'],
    ))

    # Code blocks
    styles.add(ParagraphStyle(
        name='Code',
        parent=styles['Body'],
        backColor=None,
        fontName='Courier',
        fontSize=px_to_pt(11),
        leading=em_to_pt(1.2),
        textColor=colors['pre_text'],
    ))

    styles.add(ParagraphStyle(
        name='CodeComment',
        parent=styles['Code'],
        textColor=colors['comment'],
    ))

    styles.add(ParagraphStyle(
        name='Pre',
        parent=styles['Code'],
        backColor=colors['pre_background'],
        borderPadding=px_to_pt(12),
        leftIndent=px_to_pt(12),
        rightIndent=px_to_pt(12),
        spaceBefore=px_to_pt(6),
        spaceAfter=px_to_pt(6),
        borderWidth=1,
        borderColor=colors['widget_border'],  # Used for code block border
        borderRadius=3,
        textColor=colors['pre_text'],
    ))

    # Links
    styles.add(ParagraphStyle(
        name='Link',
        parent=styles['Body'],
        textColor=colors['link'],
        underline=1,
    ))

    # Blockquotes
    styles.add(ParagraphStyle(
        name='Blockquote',
        parent=styles['Body'],
        textColor=colors['quote_text'],
        spaceAfter=em_to_pt(0.4),
    ))

    # Tables
    styles.add(ParagraphStyle(
        name='TableCell',
        parent=styles['Body'],
        backColor=None,
        spaceAfter=0,
    ))

    styles.add(ParagraphStyle(
        name='TableHeader',
        parent=styles['TableCell'],
        fontName='BerninoSans-Bold',
    ))

    return styles
