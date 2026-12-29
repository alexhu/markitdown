from __future__ import annotations

import ipaddress


def is_loopback_bind_host(host: str) -> bool:
    """Return True if host is safe to bind for an unauthenticated SSE server."""
    normalized = host.strip().lower()
    if normalized == "localhost":
        return True
    try:
        return ipaddress.ip_address(normalized).is_loopback
    except ValueError:
        return False