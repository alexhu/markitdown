import pytest
from markitdown import MarkItDown

from markitdown_mcp.http_session import _MaxBytesResponse
from markitdown_mcp.server import (
    convert_uri_to_markdown,
    enforce_local_uri_size_limit,
    mcp,
)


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


def test_enforce_local_uri_size_limit_rejects_large_data_uri() -> None:
    with pytest.raises(ValueError, match="data: URI exceeds"):
        enforce_local_uri_size_limit("data:text/plain,123456789", max_bytes=8)


def test_max_bytes_response_stops_oversized_download() -> None:
    class FakeResponse:
        def __init__(self) -> None:
            self.closed = False

        def iter_content(self, chunk_size: int = 512, decode_unicode: bool = False):
            yield b"a" * 5
            yield b"b" * 5

        def close(self) -> None:
            self.closed = True

    wrapped = _MaxBytesResponse(FakeResponse(), max_bytes=8)
    with pytest.raises(ValueError, match="exceeds maximum"):
        list(wrapped.iter_content())
    assert wrapped._response.closed is True
