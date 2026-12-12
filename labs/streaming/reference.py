"""Independent, standard-library Server-Sent Events reference parser.

The field rules follow the WHATWG HTML section "Parsing an event stream".
parse_sse consumes a complete byte stream. ReferenceParser is a generic
streaming baseline for well-sized inputs. It enforces the same 18-significant-
digit retry policy, without the production parser's memory limits.
"""

from __future__ import annotations

import codecs
import re
from typing import NamedTuple


class ReferenceEvent(NamedTuple):
    event: str
    data: str
    id: str
    retry: int | None


def _check_errors(errors: str) -> None:
    if errors not in ("strict", "replace"):
        raise ValueError("errors must be 'strict' or 'replace'")


class _Fields:
    """Apply field semantics to complete lines, with no I/O or byte handling."""

    __slots__ = ("event", "data", "id", "retry", "selected")

    def __init__(self, selected=None) -> None:
        self.selected = selected
        self.event = ""
        self.data: list[str] = []
        self.id = ""
        self.retry: int | None = None

    def consume(self, lines: list[str]) -> list[ReferenceEvent]:
        out = []
        event, data, event_id, retry = self.event, self.data, self.id, self.retry
        for line in lines:
            if not line:
                if data:
                    name = event or "message"
                    if self.selected is None or name in self.selected:
                        out.append(ReferenceEvent(name, "\n".join(data), event_id, retry))
                    data.clear()
                event = ""
                continue
            if line[0] == ":":
                continue
            name, _, value = line.partition(":")
            value = value.removeprefix(" ")
            if name == "data":
                data.append(value)
            elif name == "event":
                event = value
            elif name == "id":
                if "\0" not in value:
                    event_id = value
            elif name == "retry" and value.isascii() and value.isdecimal():
                digits = value.lstrip("0")
                if len(digits) > 18:
                    raise ValueError("retry exceeds 18 significant digits")
                retry = int(digits or "0")
        self.event, self.id, self.retry = event, event_id, retry
        return out


def parse_sse(raw: bytes, *, errors: str = "strict") -> list[ReferenceEvent]:
    """Decode once and process only lines that ended in CRLF, CR or LF."""
    _check_errors(errors)
    text = raw.decode("utf-8", errors).removeprefix("\ufeff")
    lines = re.split(r"\r\n|\r|\n", text)
    # The last split field is an unterminated line or an empty sentinel.
    # Treating it as a line would dispatch a pending event at EOF.
    lines.pop()
    return _Fields().consume(lines)


class ReferenceParser:
    """UTF-8 incremental decoder with text-level line splitting.

    Native string operations handle complete lines together. Fragments of
    a long incomplete line are joined once, when its delimiter arrives.
    Strict mode can detect malformed UTF-8 before a line is complete.
    """

    __slots__ = ("_decoder", "_fields", "_fragments", "_start", "_cr", "_status")

    def __init__(self, errors: str = "strict", *, events=None) -> None:
        _check_errors(errors)
        self._decoder = codecs.getincrementaldecoder("utf-8")(errors)
        selected = (events,) if isinstance(events, str) else events
        self._fields = _Fields(None if selected is None else frozenset(selected))
        self._fragments: list[str] = []
        self._start = True
        self._cr = False
        self._status = "open"

    def feed(self, chunk: bytes) -> list[ReferenceEvent]:
        """Return every event dispatched by this chunk, including a final CR."""
        if self._status != "open":
            raise RuntimeError("parser is closed or failed")
        try:
            text = self._decoder.decode(chunk)
            if not text:
                return []
            if self._start:
                self._start = False
                text = text.removeprefix("\ufeff")
            if self._cr:
                # A prior CR has already terminated its line.
                self._cr = False
                text = text.removeprefix("\n")
            if not text:
                return []
            if "\r" in text:
                self._cr = text.endswith("\r")
                text = text.replace("\r\n", "\n").replace("\r", "\n")
            lines = text.split("\n")
            last = lines.pop()
            if not lines:
                self._fragments.append(last)
                return []
            if self._fragments:
                self._fragments.append(lines[0])
                lines[0] = "".join(self._fragments)
                self._fragments.clear()
            if last:
                self._fragments.append(last)
            return self._fields.consume(lines)
        except ValueError:
            self._status = "failed"
            raise

    def finish(self) -> list[ReferenceEvent]:
        """Validate pending UTF-8, then discard any unfinished line or event."""
        if self._status == "closed":
            return []
        if self._status == "failed":
            raise RuntimeError("parser failed")
        try:
            # Any replacement text produced here has no line terminator.
            self._decoder.decode(b"", final=True)
        except UnicodeDecodeError:
            self._status = "failed"
            raise
        self._fragments.clear()
        self._fields = _Fields()
        self._status = "closed"
        return []
