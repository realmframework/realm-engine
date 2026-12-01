"""Bound HTTP response buffering before decoding payloads or parsing provider messages."""

import asyncio
from collections.abc import AsyncIterator, Iterator, Mapping
from typing import Any

import httpx

MAX_JSON_RESPONSE = 4 * 1024 * 1024


def identity_headers(headers: Mapping[str, str] | None = None) -> httpx.Headers:
    result = httpx.Headers(headers)
    result["Accept-Encoding"] = "identity"
    return result


def _check_encoding(response: httpx.Response) -> None:
    if response.headers.get("content-encoding", "identity").strip().lower() != "identity":
        raise httpx.DecodingError("The server returned compressed data despite an identity-only request.")


def iter_raw(response: httpx.Response) -> Iterator[bytes]:
    _check_encoding(response)
    if response.is_stream_consumed:
        yield response.content
    else:
        yield from response.iter_raw()


async def aiter_raw(response: httpx.Response) -> AsyncIterator[bytes]:
    _check_encoding(response)
    if response.is_stream_consumed:
        yield response.content
    else:
        async for data in response.aiter_raw():
            yield data


def _extend(buffer: bytearray, chunk: bytes, limit: int) -> None:
    if len(chunk) > limit - len(buffer):
        raise httpx.DecodingError("Response exceeded the configured size limit.")
    buffer.extend(chunk)


def read_capped(response: httpx.Response, limit: int) -> bytes:
    result = bytearray()
    for chunk in iter_raw(response):
        _extend(result, chunk, limit)
    return bytes(result)


def request_capped(client: httpx.Client, method: str, url: str, *, limit: int = MAX_JSON_RESPONSE, headers: Mapping[str, str] | None = None, **kwargs: Any) -> httpx.Response:
    with client.stream(method, url, headers=identity_headers(headers), **kwargs) as response:
        data = read_capped(response, limit)
        return httpx.Response(response.status_code, headers=response.headers, content=data, request=response.request)


async def post_capped(client: httpx.AsyncClient, url: str, *, headers: Mapping[str, str] | None = None, **kwargs: Any) -> httpx.Response:
    result = bytearray()
    async with client.stream("POST", url, headers=identity_headers(headers), **kwargs) as response:
        async for chunk in aiter_raw(response):
            _extend(result, chunk, MAX_JSON_RESPONSE)
        return httpx.Response(response.status_code, headers=response.headers, content=bytes(result), request=response.request)


async def lines_capped(response: httpx.Response, *, timeout: float, line_limit: int = 256 * 1024, total_limit: int = 16 * 1024 * 1024) -> AsyncIterator[str]:
    """Read newline-delimited UTF-8 without retaining an oversized partial frame."""
    line, consumed = bytearray(), 0
    chunks = aiter_raw(response)
    deadline = asyncio.get_running_loop().time() + timeout
    while True:
        try:
            async with asyncio.timeout_at(deadline):
                chunk = await anext(chunks)
        except StopAsyncIteration:
            break
        consumed += len(chunk)
        if consumed > total_limit:
            raise httpx.DecodingError("Stream exceeded the configured size limit.")
        start = 0
        while (end := chunk.find(b"\n", start)) != -1:
            _extend(line, chunk[start:end], line_limit)
            yield line.removesuffix(b"\r").decode("utf-8", errors="replace")
            line.clear()
            start = end + 1
        _extend(line, chunk[start:], line_limit)
    if line:
        yield line.removesuffix(b"\r").decode("utf-8", errors="replace")
