from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import AsyncIterator

import anyio.to_thread
from markitdown import MarkItDown
from mcp.server.fastmcp import Context, FastMCP

SUPPORTED_URI_SCHEMES = ("file:", "data:", "http:", "https:")


@dataclass
class AppContext:
    markitdown: MarkItDown


@asynccontextmanager
async def lifespan(_server: FastMCP) -> AsyncIterator[AppContext]:
    yield AppContext(markitdown=MarkItDown())


mcp = FastMCP(
    "markitdown",
    instructions=(
        "Convert documents to Markdown using MarkItDown. "
        f"Supported URI schemes: {', '.join(SUPPORTED_URI_SCHEMES)}."
    ),
    lifespan=lifespan,
)


async def convert_uri_to_markdown(markitdown: MarkItDown, uri: str) -> str:
    """Convert a URI to markdown without blocking the event loop."""
    result = await anyio.to_thread.run_sync(markitdown.convert_uri, uri.strip())
    return result.markdown


@mcp.tool()
async def convert_to_markdown(uri: str, ctx: Context) -> str:
    """Convert a resource described by an http:, https:, file: or data: URI to markdown."""
    app_ctx: AppContext = ctx.request_context.lifespan_context
    return await convert_uri_to_markdown(app_ctx.markitdown, uri)
