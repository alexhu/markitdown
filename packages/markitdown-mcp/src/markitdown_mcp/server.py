from __future__ import annotations

import os
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import AsyncIterator

import anyio
import anyio.to_thread
from markitdown import MarkItDown
from markitdown._uri_utils import file_uri_to_path, parse_data_uri
from mcp.server.fastmcp import Context, FastMCP

from markitdown_mcp.http_session import LimitedRequestsSession

SUPPORTED_URI_SCHEMES = ("file:", "data:", "http:", "https:")

MAX_INPUT_BYTES = int(os.environ.get("MARKITDOWN_MCP_MAX_INPUT_BYTES", 52_428_800))
MAX_CONCURRENT_CONVERSIONS = int(
    os.environ.get("MARKITDOWN_MCP_MAX_CONCURRENT_CONVERSIONS", 4)
)
CONNECT_TIMEOUT = float(os.environ.get("MARKITDOWN_MCP_CONNECT_TIMEOUT", "10"))
READ_TIMEOUT = float(os.environ.get("MARKITDOWN_MCP_READ_TIMEOUT", "60"))
OVERALL_TIMEOUT = float(os.environ.get("MARKITDOWN_MCP_OVERALL_TIMEOUT", "120"))


@dataclass
class AppContext:
    markitdown: MarkItDown
    conversion_semaphore: anyio.Semaphore


def create_markitdown() -> MarkItDown:
    session = LimitedRequestsSession(
        connect_timeout=CONNECT_TIMEOUT,
        read_timeout=READ_TIMEOUT,
        max_bytes=MAX_INPUT_BYTES,
    )
    return MarkItDown(requests_session=session)


def enforce_local_uri_size_limit(uri: str, max_bytes: int | None = None) -> None:
    """Reject file: and data: URIs whose payload exceeds max_bytes."""
    limit = MAX_INPUT_BYTES if max_bytes is None else max_bytes
    stripped = uri.strip()
    if stripped.startswith("data:"):
        _, _, data = parse_data_uri(stripped)
        if len(data) > limit:
            raise ValueError(
                f"data: URI exceeds maximum allowed size ({limit} bytes)"
            )
        return

    if stripped.startswith("file:"):
        netloc, path = file_uri_to_path(stripped)
        if netloc and netloc != "localhost":
            raise ValueError(
                f"Unsupported file URI: {stripped}. Netloc must be empty or localhost."
            )
        try:
            size = os.path.getsize(path)
        except OSError as exc:
            raise ValueError(f"Cannot access file URI: {stripped}") from exc
        if size > limit:
            raise ValueError(
                f"Local file exceeds maximum allowed size ({limit} bytes)"
            )


def convert_uri_sync(markitdown: MarkItDown, uri: str) -> str:
    enforce_local_uri_size_limit(uri)
    result = markitdown.convert_uri(uri.strip())
    return result.markdown


@asynccontextmanager
async def lifespan(_server: FastMCP) -> AsyncIterator[AppContext]:
    yield AppContext(
        markitdown=create_markitdown(),
        conversion_semaphore=anyio.Semaphore(MAX_CONCURRENT_CONVERSIONS),
    )


mcp = FastMCP(
    "markitdown",
    instructions=(
        "Convert documents to Markdown using MarkItDown. "
        f"Supported URI schemes: {', '.join(SUPPORTED_URI_SCHEMES)}."
    ),
    lifespan=lifespan,
)


async def convert_uri_to_markdown(
    markitdown: MarkItDown,
    uri: str,
    *,
    conversion_semaphore: anyio.Semaphore | None = None,
) -> str:
    """Convert a URI to markdown without blocking the event loop."""
    semaphore = conversion_semaphore or anyio.Semaphore(MAX_CONCURRENT_CONVERSIONS)

    async with semaphore:
        with anyio.fail_after(OVERALL_TIMEOUT):
            return await anyio.to_thread.run_sync(convert_uri_sync, markitdown, uri)


@mcp.tool()
async def convert_to_markdown(uri: str, ctx: Context) -> str:
    """Convert a resource described by an http:, https:, file: or data: URI to markdown."""
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return await convert_uri_to_markdown(
        app_ctx.markitdown,
        uri,
        conversion_semaphore=app_ctx.conversion_semaphore,
    )