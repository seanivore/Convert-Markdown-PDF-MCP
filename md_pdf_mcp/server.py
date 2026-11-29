"""MCP server exposing one tool, convert_markdown."""

from pathlib import Path
from typing import Literal

from mcp.server.fastmcp import FastMCP

from .converter import convert_markdown_to_pdf

mcp = FastMCP("md-pdf-mcp")


@mcp.tool()
def convert_markdown(
    markdown: str,
    output_path: str,
    theme: Literal["light", "high-contrast"] = "light",
) -> str:
    """Convert a Markdown string to a styled PDF file.

    Args:
        markdown: The Markdown content to convert.
        output_path: Where to write the PDF. ".pdf" is appended if missing. Relative paths
            resolve against the server's working directory, so pass an absolute path.
        theme: "light" (default) or "high-contrast". Changes code-block, quote, and table colors.
    """
    path = Path(output_path).expanduser()
    if path.suffix.lower() != ".pdf":
        path = path.with_name(path.name + ".pdf")
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    convert_markdown_to_pdf(markdown, str(path), theme)
    return f"Saved PDF to {path}"


def serve() -> None:
    mcp.run()
