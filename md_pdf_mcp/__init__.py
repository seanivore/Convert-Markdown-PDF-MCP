"""md-pdf-mcp: an MCP server that converts Markdown to PDF in VS Code's markdown style."""

from .converter import (
    ImageError,
    InvalidMarkdownError,
    MDPDFError,
    PDFGenerationError,
    convert_markdown_to_pdf,
)

__version__ = "0.2.0"


def main() -> None:
    """Console-script entry point: run the MCP server over stdio."""
    from .server import serve

    serve()
