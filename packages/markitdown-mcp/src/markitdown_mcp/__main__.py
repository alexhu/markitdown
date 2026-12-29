import sys

from markitdown_mcp.host_policy import is_loopback_bind_host
from markitdown_mcp.server import mcp


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Run MCP-based MarkItDown server")
    parser.add_argument(
        "--sse",
        action="store_true",
        help="Run the server with SSE transport rather than STDIO (default: False)",
    )
    parser.add_argument(
        "--host",
        default=None,
        help="Host to bind to in SSE mode (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Port to listen on in SSE mode (default: 3001)",
    )
    args = parser.parse_args()

    if not args.sse and (args.host is not None or args.port is not None):
        parser.error("Host and port arguments are only valid when using SSE transport.")
        sys.exit(1)

    if args.sse:
        host = args.host if args.host is not None else "127.0.0.1"
        if not is_loopback_bind_host(host):
            print(
                "SSE mode only supports loopback hosts "
                f"(refusing {host!r}). Use 127.0.0.1 or localhost, "
                "or place an authenticated gateway in front of the server.",
                file=sys.stderr,
            )
            sys.exit(1)
        mcp.settings.host = host
        mcp.settings.port = args.port if args.port is not None else 3001
        mcp.run(transport="sse")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
