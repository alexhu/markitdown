import pytest

from markitdown_mcp.host_policy import is_loopback_bind_host


@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("127.0.0.1", True),
        ("localhost", True),
        ("::1", True),
        ("0.0.0.0", False),
        ("192.168.1.1", False),
        ("example.com", False),
    ],
)
def test_is_loopback_bind_host(host: str, expected: bool) -> None:
    assert is_loopback_bind_host(host) is expected