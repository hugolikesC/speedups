"""Lazy UTF-8 lines and newline-delimited JSON from arbitrary byte chunks.

LF, CRLF and CR delimit records. Unicode line separators and any initial BOM
remain data. Byte limits exclude the delimiter. The final unterminated
record can be emitted, silently dropped without decoding, or rejected.
No source is read ahead of the current chunk.
"""

from __future__ import annotations

import json
import math
import re
from typing import AsyncIterable, AsyncIterator, Iterable, Iterator

Chunk = bytes | bytearray | memoryview
_BREAK = re.compile(rb"[\r\n]").search


class LineLimitError(ValueError):
    """A record exceeded max_line_bytes."""


class UnterminatedLineError(ValueError):
    """EOF interrupted a record under the error policy."""


class NDJSONError(ValueError):
    """Malformed JSON with a one-based physical line number."""

    def __init__(self, line_number: int, reason: str):
        self.line_number = line_number
        super().__init__(f"invalid JSON on line {line_number}: {reason}")


class LineReader:
    """One stream per reader. Exhaust an iter_feed result before the next call.

    A delimiter ends the current line immediately, even at a trailing CR.
    A following LF is swallowed. No extra line is invented after a delimiter.
    Incomplete lines use a single byte buffer. After the first yield, at
    most 16 KiB of already available bytes can be split into raw lines at
    once. Each complete line is decoded only when the caller requests it.
    """

    __slots__ = ("_limit", "_errors", "_eof", "_empty", "_tail", "_cr", "_state")

    def __init__(self, *, max_line_bytes: int = 1 << 20, errors: str = "strict",
                 eof: str = "emit", keep_empty: bool = True):
        if type(max_line_bytes) is not int or max_line_bytes < 0:
            raise ValueError("max_line_bytes must be a nonnegative integer")
        if errors not in ("strict", "replace"):
            raise ValueError("errors must be 'strict' or 'replace'")
        if eof not in ("emit", "drop", "error"):
            raise ValueError("eof must be 'emit', 'drop' or 'error'")
        if type(keep_empty) is not bool:
            raise TypeError("keep_empty must be a boolean")
        self._limit, self._errors = max_line_bytes, errors
        self._eof, self._empty = eof, keep_empty
        self._tail = bytearray()
        self._cr = False
        self._state = "open"

    def iter_feed(self, chunk: Chunk) -> Iterator[str]:
        """Yield as lines arrive. Abandoning a partially read chunk fails closed."""
        return self._read((chunk,))

    def _read(self, chunks: Iterable[Chunk]) -> Iterator[str]:
        if self._state != "open":
            raise RuntimeError("reader is closed, failed or busy")
        self._state = "busy"
        tail = self._tail
        limit, errors, empty = self._limit, self._errors, self._empty
        batch = min(limit, 16384)
        try:
            for chunk in chunks:
                if not isinstance(chunk, bytes):
                    if not isinstance(chunk, (bytearray, memoryview)):
                        raise TypeError("expected a byte chunk")
                    chunk = bytes(chunk)
                n = len(chunk)
                if not n:
                    continue
                if n == 1 and chunk[0] not in (10, 13):
                    self._cr = False
                    if len(tail) == limit:
                        raise LineLimitError("line exceeds max_line_bytes")
                    tail.append(chunk[0])
                    continue
                if n <= 128 and 10 not in chunk and 13 not in chunk:
                    self._cr = False
                    if len(tail) + n > limit:
                        raise LineLimitError("line exceeds max_line_bytes")
                    tail.extend(chunk)
                    continue
                pos = int(self._cr and chunk[0] == 10)
                self._cr = False
                # Common small LF-only chunks can use the native single-byte scan.
                # Large inputs use a bounded search to avoid a whole-chunk prescan.
                lf_only = n <= 65536 and 13 not in chunk
                while pos < n:
                    if lf_only:
                        end = chunk.find(b"\n", pos)
                        after = end + 1
                    else:
                        hit = _BREAK(chunk, pos, min(n, pos + limit - len(tail) + 1))
                        if hit is None:
                            end = -1
                        else:
                            end, after = hit.span()
                            # The LF of a CRLF may lie just beyond the byte limit.
                            if chunk[after - 1] == 13:
                                if after == n:
                                    self._cr = True
                                elif chunk[after] == 10:
                                    after += 1
                    stop = n if end < 0 else end
                    if len(tail) + stop - pos > limit:
                        raise LineLimitError("line exceeds max_line_bytes")
                    if end < 0:
                        tail.extend(chunk[pos:])
                        break
                    if tail:
                        tail.extend(chunk[pos:end])
                        text = tail.decode("utf-8", errors)
                        tail.clear()
                    else:
                        text = chunk[pos:end].decode("utf-8", errors)
                    pos = after
                    if text or empty:
                        yield text
                    del text
                    # Once the first line is delivered, split a bounded block.
                    # An interior block must end at a real delimiter.
                    if n - pos >= 128 and batch >= 128:
                        stop = n
                        if n - pos > batch:
                            stop = 1 + max(chunk.rfind(b"\n", pos, pos+batch),
                                           chunk.rfind(b"\r", pos, pos+batch))
                            if not stop:
                                continue
                        rows = chunk[pos:stop].splitlines()
                        pos = stop
                        if chunk[stop-1] not in (10, 13):
                            tail.extend(rows.pop())
                        elif chunk[stop-1] == 13:
                            if stop == n:
                                self._cr = True
                            elif chunk[stop] == 10:
                                pos += 1
                        for raw in rows:
                            if raw or empty:
                                yield raw.decode("utf-8", errors)
                        del rows
        except BaseException:
            self._state = "failed"
            tail.clear()
            raise
        finally:
            if self._state == "busy":
                self._state = "open"

    def feed(self, chunk: Chunk) -> list[str]:
        """Collect one chunk. For large chunks use iter_feed for backpressure."""
        return list(self.iter_feed(chunk))

    def finish(self) -> list[str]:
        """Close once and apply the configured EOF policy to any pending bytes."""
        if self._state == "closed":
            return []
        if self._state != "open":
            raise RuntimeError("reader failed or is busy")
        self._state = "failed"
        result = []
        try:
            if self._tail:
                if self._eof == "error":
                    raise UnterminatedLineError("unterminated final line")
                if self._eof == "emit":
                    result.append(self._tail.decode("utf-8", self._errors))
            self._state = "closed"
            return result
        finally:
            self._tail.clear()


def iter_lines(chunks: Iterable[Chunk], **options) -> Iterator[str]:
    """Iterate decoded lines without materializing the input or batches."""
    reader = LineReader(**options)
    yield from reader._read(chunks)
    yield from reader.finish()


async def aiter_lines(chunks: AsyncIterable[Chunk], **options) -> AsyncIterator[str]:
    """Async source with the same line, limit and EOF policies."""
    reader = LineReader(**options)
    async for chunk in chunks:
        for text in reader.iter_feed(chunk):
            yield text
    for text in reader.finish():
        yield text


def _finite(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("nonfinite number")
    return value


_JSON = json.JSONDecoder(parse_constant=_finite, parse_float=_finite)


def iter_ndjson(chunks: Iterable[Chunk], *, skip_blank: bool = True,
                max_line_bytes: int = 1 << 20, errors: str = "strict",
                eof: str = "emit") -> Iterator[object]:
    """Decode one JSON value per line, including null, strings and numbers.

    Blank lines are skipped by default. JSON object keys follow the standard
    decoder's last-value rule. Nonfinite numbers are rejected. To send log
    records to FeedConsumer.accept_json, use iter_lines to avoid decoding twice.
    """
    if type(skip_blank) is not bool:
        raise TypeError("skip_blank must be a boolean")
    lines = iter_lines(chunks, max_line_bytes=max_line_bytes, errors=errors, eof=eof)
    for number, text in enumerate(lines, 1):
        if skip_blank and (not text or text.isspace()):
            continue
        try:
            value = _JSON.decode(text)
        except (ValueError, RecursionError, OverflowError) as exc:
            raise NDJSONError(number, str(exc)) from exc
        yield value
