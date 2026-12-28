"""Record writers for the final stage of a calculation."""
from __future__ import annotations

from json import JSONEncoder

_compact = JSONEncoder(ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode
_rows = JSONEncoder(ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode


class Objects:
    """Checked portable writer matching the optional flat UTF-8 object writer."""

    __slots__ = ()

    def encode(self, record, /):
        if type(record) is not dict:
            raise TypeError("expected a plain dict")
        for key, value in record.items():
            if type(key) is not str:
                raise TypeError("expected plain string labels")
            if type(value) is int:
                if not -(1 << 63) <= value < (1 << 63):
                    raise ValueError("integer outside the signed 64-bit range")
            elif value is not None and type(value) is not bool and type(value) is not str:
                raise TypeError("expected a string, integer, boolean or None")
        return _compact(record).encode("utf-8")

    def clear(self):
        """No retained records."""


class Output:
    """Encode only after the whole frame is available and before state commits."""

    __slots__ = ("names", "style", "writer", "verify", "last", "data")

    def __init__(self, engine, names, style):
        if type(style) is not str:
            raise TypeError("style must be a plain string")
        if style not in ("rows", "object"):
            raise ValueError("style must be 'rows' or 'object'")
        if type(names) is not tuple or any(type(k) is not str for k in names):
            raise TypeError("names must be a plain tuple of plain strings")
        if len(set(names)) != len(names):
            raise ValueError("expected distinct labels")
        self.names, self.style = names, style
        self.writer = engine.rows(names) if style == "rows" else engine.objects()
        self.verify = engine.verify
        self.last = self.data = None

    def encode(self, values):
        if len(values) != len(self.names):
            raise ValueError("one name is required per result")
        if self.last is values:
            result = self.data
        else:
            payload = values if self.style == "rows" else dict(zip(self.names, values))
            result = self.writer.encode(payload)
        if self.verify:
            pairs = zip(self.names, values)
            if self.style == "rows":
                reference = (_rows(sorted(pairs)) + "\n").encode("ascii")
            else:
                reference = _compact(dict(pairs)).encode("utf-8")
            if result != reference:
                raise AssertionError("encoded bytes differ from independent reference")
        self.last, self.data = values, result
        return result

    def clear(self):
        self.writer.clear()
        self.last = self.data = None
