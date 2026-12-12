"""Bounded, transport-independent Server-Sent Events decoder for Python 3.10+.

Pass decoded HTTP body bytes. A connection owns one parser. Either consume
the returned lists or exhaust each lazy iterator before feeding more bytes.
"""

from __future__ import annotations

import re
from typing import AsyncIterable, AsyncIterator, Iterable, Iterator, NamedTuple

_LF_BATCH = re.compile(r"^data: ?(.*)\n\n", re.M).findall
_NAMED_BATCH = re.compile(r"^event: ?(.*)\ndata: ?(.*)\n\n", re.M).findall
_ID_BATCH = re.compile(r"^id: ?(.*)\ndata: ?(.*)\n\n", re.M).findall
_FULL_BATCH = re.compile(r"^id: ?(.*)\nevent: ?(.*)\ndata: ?(.*)\n\n", re.M).findall
_FULL_R_BATCH = re.compile(r"^event: ?(.*)\nid: ?(.*)\ndata: ?(.*)\n\n", re.M).findall

_BOM = b"\xef\xbb\xbf"
# The simple expression can consume any non-LF octet because the chunk has
# already been found to contain no CR. Neither expression can cross a line.
_LF = re.compile(rb"(?:event: ?(.*)\n)?data: ?(.*)\n\n").match
_MIXED = re.compile(rb"(?:event: ?([^\r\n]*)\r?\n)?data: ?([^\r\n]*)\r?\n\r?\n").match
_END = re.compile(rb"\r\n?|\n").search


class SSEEvent(NamedTuple):
    """One dispatched event, including the current sticky ID and retry time in ms."""
    event: str
    data: str
    id: str = ""
    retry: int | None = None


class SSELimitError(ValueError):
    """A stream exceeded a configured resource or numeric limit."""


def _event_filter(events: Iterable[str] | str | None) -> frozenset[str] | None:
    if events is None:
        return None
    names = frozenset([events] if isinstance(events, str) else events)
    if any(type(name) is not str for name in names):
        raise TypeError("event names must be strings")
    return names


class SSEParser:
    """Incrementally decode event-stream bytes. No I/O, threads or dependencies.

    Line and event bounds are in bytes of field and comment lines, excluding
    the initial BOM and line terminators. Retry accepts up to 18 significant
    ASCII digits. Only strict and replacement UTF-8 decoding are supported.
    events selects names at dispatch. Fields, limits, and UTF-8 validation
    still apply to skipped records, including sticky metadata.
    """

    __slots__ = (
        "_errors", "_max_line", "_max_event", "_max_data", "_fast",
        "_tail", "_first", "_cr", "_size", "_name", "_parts", "_state",
        "_id", "_retry", "_events",
    )

    def __init__(
        self, *, errors: str = "strict", max_line_bytes: int = 1 << 20,
        max_event_bytes: int = 8 << 20, max_data_lines: int = 65536,
        events: Iterable[str] | str | None = None,
    ) -> None:
        if errors not in ("strict", "replace"):
            raise ValueError("errors must be 'strict' or 'replace'")
        for limit in (max_line_bytes, max_event_bytes, max_data_lines):
            if type(limit) is not int or limit < 1:
                raise ValueError("all stream limits must be positive integers")
        self._events = _event_filter(events)
        self._errors = errors
        self._max_line = max_line_bytes
        self._max_event = max_event_bytes
        self._max_data = max_data_lines
        self._fast = min(max_line_bytes, max_event_bytes)
        self._tail = bytearray()
        self._first = True
        self._cr = False
        self._size = 0
        self._name = ""
        self._parts: list[str] = []
        self._id = ""
        self._retry: int | None = None
        self._state = "open"

    @property
    def last_event_id(self) -> str:
        """Last accepted id field, including a reset to the empty string."""
        return self._id

    @property
    def retry(self) -> int | None:
        """Most recent valid retry field in milliseconds, if any."""
        return self._retry

    def _bounds(self, count: int) -> None:
        if count > self._max_line:
            raise SSELimitError("SSE line exceeds max_line_bytes")
        if self._size + count > self._max_event:
            raise SSELimitError("SSE block exceeds max_event_bytes")

    def _line(self, raw: bytes | bytearray) -> SSEEvent | None:
        if not raw:
            self._size = 0
            name, self._name = self._name, ""
            if self._parts:
                if self._events is not None and (name or "message") not in self._events:
                    self._parts.clear()
                    return None
                event = SSEEvent(name or "message", "\n".join(self._parts), self._id, self._retry)
                self._parts.clear()
                return event
            return None
        self._size += len(raw)
        # Decoding the complete line validates even ignored fields and comments.
        line = raw.decode("utf-8", self._errors)
        if line[0] == ":":
            return None
        key, _, value = line.partition(":")
        value = value.removeprefix(" ")
        if key == "data":
            if len(self._parts) >= self._max_data:
                raise SSELimitError("too many data lines in one event")
            self._parts.append(value)
        elif key == "event":
            self._name = value
        elif key == "id" and "\0" not in value:
            self._id = value
        elif key == "retry" and value.isascii() and value.isdecimal():
            digits = value.lstrip("0")
            if len(digits) > 18:
                raise SSELimitError("retry exceeds 18 significant digits")
            self._retry = int(digits or "0")
        return None

    def iter_feed(self, chunk: bytes) -> Iterator[SSEEvent]:
        """Yield immediately at blank lines. Abandoning a live iterator fails closed."""
        if self._state != "open":
            raise RuntimeError("parser is closed, failed, or already being consumed")
        if not isinstance(chunk, bytes):
            raise TypeError("feed bytes, not text")
        if not chunk:
            return
        self._state = "busy"
        try:
            end = len(chunk)
            pos = 0
            if self._cr:
                pos = int(chunk[0] == 10)
                self._cr = False
            pending = self._tail
            if self._first:
                # Delay only a genuine partial BOM (at most two bytes).
                if pending or chunk[0] == 0xEF:
                    need = 3 - len(pending)
                    prefix = bytes(pending) + chunk[:need]
                    if prefix == _BOM:
                        pos = need
                        pending.clear()
                    elif _BOM.startswith(prefix):
                        pending.extend(chunk)
                        return
                self._first = False
            match = _MIXED if end > 65536 or 13 in chunk else _LF
            errors = self._errors
            while pos < end:
                # At a real block boundary, recognize exactly one data line,
                # optionally preceded by an event name. A conservative upper
                # bound on the entire wire frame enforces both size limits.
                if not pending and not self._size:
                    hit = match(chunk, pos, min(end, pos + self._fast))
                    if hit is not None:
                        name, data = hit.groups()
                        pos = hit.end()
                        kind = name.decode("utf-8", errors) if name else "message"
                        text = data.decode("utf-8", errors)
                        if self._events is None or kind in self._events:
                            yield SSEEvent(kind, text, self._id, self._retry)
                        continue
                # Search only newly supplied bytes. An unfinished line is
                # appended once and never rescanned on subsequent calls.
                sep = _END(chunk, pos)
                last = end if sep is None else sep.start()
                count = len(pending) + last - pos
                self._bounds(count)
                if sep is None:
                    pending.extend(chunk[pos:])
                    return
                if pending:
                    pending.extend(chunk[pos:last])
                    event = self._line(pending)
                    pending.clear()
                else:
                    event = self._line(chunk[pos:last])
                pos = sep.end()
                self._cr = pos == end and chunk[-1] == 13
                if event is not None:
                    yield event
        except BaseException:
            self._state = "failed"
            self._tail.clear()
            self._parts.clear()
            raise
        finally:
            if self._state == "busy":
                self._state = "open"

    def _many(self, chunk: bytes) -> list[SSEEvent] | None:
        """Parse a bounded run of complete single-data-line events.

        Use anchored matches between two known blank-line boundaries.
        Only a full accounting of all LF delimiters can commit this path.
        Before commitment, declining leaves parser state untouched.
        """
        cr = 13 in chunk
        blank = b"\r\n\r\n" if cr else b"\n\n"
        start = 0
        if self._tail or self._size or self._cr:
            first = chunk.find(blank)
            if first < 0:
                return None
            start = first + len(blank)
        last = chunk.rfind(blank, start)
        if last < start + 256:
            return None
        stop = last + len(blank)
        body = chunk[start:stop]
        if cr:
            body = body.replace(b"\r\n", b"\n")
            if 13 in body:
                return None
        try:
            text = body.decode("utf-8", self._errors)
        except UnicodeDecodeError:
            return None
        # Every match starts on a fresh line and consumes an exact LF count.
        # If any text was skipped, at least one LF remains unaccounted for.
        first = text[0]
        if first == "d":
            if text.startswith("data: "):
                fields = text[6:-2].split("\n\ndata: ")
            else:
                fields = _LF_BATCH(text)
            lines = 2
        elif first == "e":
            reverse = "\nid:" in text
            fields = (_FULL_R_BATCH if reverse else _NAMED_BATCH)(text)
            lines = 4 if reverse else 3
        elif first == "i":
            full = "\nevent:" in text
            fields = (_FULL_BATCH if full else _ID_BATCH)(text)
            lines = 4 if full else 3
        else:
            return None
        if lines * len(fields) != text.count("\n") or "\0" in text:
            return None
        out = list(self.iter_feed(chunk[:start])) if start else []
        self._first = False
        current, retry, allow = self._id, self._retry, self._events
        if lines == 2:
            if allow is None or "message" in allow:
                out.extend([SSEEvent("message", v, current, retry) for v in fields])
        elif first == "e" and lines == 3:
            out.extend([SSEEvent(e or "message", v, current, retry) for e, v in fields
                        if allow is None or (e or "message") in allow])
        elif lines == 3:
            self._id = fields[-1][0]
            if allow is None or "message" in allow:
                out.extend([SSEEvent("message", v, k, retry) for k, v in fields])
        elif first == "e":
            self._id = fields[-1][1]
            out.extend([SSEEvent(e or "message", v, k, retry) for e, k, v in fields
                        if allow is None or (e or "message") in allow])
        else:
            self._id = fields[-1][0]
            out.extend([SSEEvent(e or "message", v, k, retry) for k, e, v in fields
                        if allow is None or (e or "message") in allow])
        if stop < len(chunk):
            out.extend(self.iter_feed(chunk[stop:]))
        return out

    def feed(self, chunk: bytes) -> list[SSEEvent]:
        """Collect events dispatched by one chunk, using bounded batch scans."""
        if self._state != "open" or not isinstance(chunk, bytes):
            return list(self.iter_feed(chunk))
        if not chunk:
            return []
        tail = self._tail
        if self._first:
            if tail or chunk[0] == 0xEF:
                return list(self.iter_feed(chunk))
            self._first = False
        if len(chunk) >= 1024:
            if len(chunk) <= min(262144, self._fast):
                result = self._many(chunk)
                if result is not None:
                    return result
            return list(self.iter_feed(chunk))
        if self._size + len(tail) + len(chunk) > self._fast:
            return list(self.iter_feed(chunk))
        if self._cr:
            self._cr = False
            if chunk[0] == 10:
                chunk = chunk[1:]
        if 13 in chunk:
            self._cr = chunk[-1] == 13
            chunk = chunk.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        elif 10 not in chunk:
            tail.extend(chunk)
            return []
        self._state = "busy"
        try:
            lines = chunk.split(b"\n")
            if tail:
                lines[0] = tail + lines[0]
                tail.clear()
            tail.extend(lines.pop())
            out = []
            for line in lines:
                event = self._line(line)
                if event is not None:
                    out.append(event)
            return out
        except BaseException:
            self._state = "failed"
            tail.clear()
            self._parts.clear()
            raise
        finally:
            if self._state == "busy":
                self._state = "open"

    def finish(self) -> list[SSEEvent]:
        """Validate the last partial line. EOF alone never dispatches an event."""
        if self._state == "closed":
            return []
        if self._state != "open":
            raise RuntimeError("parser failed or is already being consumed")
        self._state = "failed"
        try:
            if self._tail:
                self._bounds(len(self._tail))
                self._tail.decode("utf-8", self._errors)
            self._state = "closed"
            return []
        finally:
            self._tail.clear()
            self._parts.clear()


def iter_events(chunks: Iterable[bytes], *, parser_type=SSEParser, **options) -> Iterator[SSEEvent]:
    """Stream an iterable of decoded body chunks. None are prefetched."""
    parser = parser_type(**options)
    for chunk in chunks:
        yield from parser.iter_feed(chunk)
    yield from parser.finish()


async def aiter_events(chunks: AsyncIterable[bytes], *, parser_type=SSEParser,
                       **options) -> AsyncIterator[SSEEvent]:
    """Async equivalent with backpressure from the consumer."""
    parser = parser_type(**options)
    async for chunk in chunks:
        for event in parser.iter_feed(chunk):
            yield event
    for event in parser.finish():
        yield event
