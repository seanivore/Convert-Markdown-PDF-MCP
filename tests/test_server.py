"""Starts the server over stdio from an unrelated working directory and calls the tool."""

import sys

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run_session(cwd, output):
    params = StdioServerParameters(command=sys.executable, args=["-m", "md_pdf_mcp"], cwd=str(cwd))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            ok = await session.call_tool("convert_markdown", {"markdown": "# Hi\n\nBody.", "output_path": str(output)})
            bad = await session.call_tool("convert_markdown", {"markdown": "# Hi", "output_path": str(output), "theme": "dark"})
            return [t.name for t in tools.tools], ok, bad


def test_server_from_another_directory(tmp_path):
    output = tmp_path / "out" / "hello"
    names, ok, bad = anyio.run(run_session, tmp_path, output)
    assert names == ["convert_markdown"]
    assert not ok.isError, ok.content
    assert (tmp_path / "out" / "hello.pdf").stat().st_size > 1000
    assert bad.isError
