import pytest
from markitdown import MarkItDown

from markitdown_mcp.server import convert_uri_to_markdown, mcp


@pytest.mark.asyncio
async def test_convert_data_uri_to_markdown() -> None:
    markdown = await convert_uri_to_markdown(
        MarkItDown(),
        "data:text/plain;charset=utf-8,hello%20world",
    )
    assert "hello world" in markdown


@pytest.mark.asyncio
async def test_convert_strips_uri_whitespace() -> None:
    markdown = await convert_uri_to_markdown(
        MarkItDown(),
        "  data:text/plain,trimmed  ",
    )
    assert "trimmed" in markdown


def test_mcp_server_exposes_convert_tool() -> None:
    tools = {tool.name for tool in mcp._tool_manager.list_tools()}
    assert "convert_to_markdown" in tools
