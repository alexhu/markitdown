from __future__ import annotations

from typing import Iterator

import requests


class _MaxBytesResponse:
    """Cap bytes consumed from a streaming HTTP response."""

    def __init__(self, response: requests.Response, max_bytes: int) -> None:
        self._response = response
        self._max_bytes = max_bytes

    def raise_for_status(self) -> None:
        self._response.raise_for_status()

    @property
    def headers(self) -> requests.structures.CaseInsensitiveDict[str]:
        return self._response.headers

    @property
    def url(self) -> str:
        return self._response.url

    def iter_content(
        self, chunk_size: int = 512, decode_unicode: bool = False
    ) -> Iterator[bytes | str]:
        total = 0
        for chunk in self._response.iter_content(
            chunk_size=chunk_size, decode_unicode=decode_unicode
        ):
            if not chunk:
                continue
            total += len(chunk)
            if total > self._max_bytes:
                self._response.close()
                raise ValueError(
                    "Remote resource exceeds maximum allowed size "
                    f"({self._max_bytes} bytes)"
                )
            yield chunk

    def close(self) -> None:
        self._response.close()


class LimitedRequestsSession(requests.Session):
    """requests.Session that applies timeouts and download size limits to GETs."""

    def __init__(
        self,
        *,
        connect_timeout: float,
        read_timeout: float,
        max_bytes: int,
    ) -> None:
        super().__init__()
        self._timeout = (connect_timeout, read_timeout)
        self._max_bytes = max_bytes

    def get(self, url: str, **kwargs):  # type: ignore[no-untyped-def]
        kwargs.setdefault("timeout", self._timeout)
        kwargs.setdefault("stream", True)
        response = super().get(url, **kwargs)
        return _MaxBytesResponse(response, self._max_bytes)