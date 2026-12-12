"""Experimental pure-Python writer for a fixed tuple of scalar JSON fields."""

from itertools import compress
from json.encoder import encode_basestring_ascii as _quote
from operator import itemgetter, ne


# Input groups and output pages are independent. A name can sort anywhere.
_GROUP = 48
_WIDE = 128
_PAGE = 64  # alternating label/value strings, or 32 fields


def make(names):
    """Create one writer for a stream of snapshots in the given label order."""
    return FixedRows(names)


class FixedRows:
    """Produce a complete compact ASCII JSON line on each call.

    Labels must be unique plain strings in a tuple. Use one caller at a time.
    Values are plain strings, plain integers in [-10**18, 10**18], or None.
    """

    __slots__ = (
        "_width", "_order", "_locations", "_groups", "_parts", "_template",
        "_previous", "_answer", "_fragments", "_pages", "_scattered",
    )

    def __init__(self, names: tuple[str, ...]):
        if type(names) is not tuple or any(type(k) is not str for k in names):
            raise TypeError("expected a tuple of plain string labels")
        self._width = n = len(names)
        if len(set(names)) != n:
            raise ValueError("expected distinct labels")

        indices = list(range(n))
        order = sorted(indices, key=names.__getitem__)
        self._order = None if order == indices else itemgetter(*order)
        self._locations = locations = [None] * n
        self._parts = parts = [""] * (2 * n + 1)
        for rank, i in enumerate(order):
            slot = 2 * rank + 1
            locations[i] = (i, slot)
            parts[slot - 1] = ("],[" if rank else "[[") + _quote(names[i]) + ","
        parts[-1] = "]]\n" if n else "[]\n"
        self._groups = None if n < _WIDE else [
            (slice(i, i + _GROUP), locations[i:i + _GROUP]) for i in range(0, n, _GROUP)
        ]
        self._template = self._previous = self._answer = self._pages = None
        self._fragments = self._scattered = False

    def clear(self) -> None:
        """Discard all row data. Keep the layout including any integer template."""
        self._previous = self._answer = self._pages = None
        self._parts[1::2] = [""] * self._width
        self._fragments = self._scattered = False

    def encode(self, values: tuple[int | str | None, ...]) -> bytes:
        """Validate every new tuple before reusing any part of a prior reply."""
        if type(values) is not tuple:
            raise TypeError("expected a plain tuple of values")
        if len(values) != self._width:
            raise ValueError("supply exactly one value per label")
        if values is self._previous:
            return self._answer
        for value in values:
            kind = type(value)
            if kind is int:
                if value > 10**18 or value < -10**18:
                    raise ValueError("integer magnitude must be at most 10**18")
            elif kind is not str and value is not None:
                raise TypeError("expected a plain int, str or None in each slot")
        return self._write(values)

    def encode_trusted(self, values: tuple[int | str | None, ...]) -> bytes:
        """Check tuple shape only. The caller guarantees every scalar invariant."""
        if type(values) is not tuple:
            raise TypeError("expected a plain tuple of values")
        if len(values) != self._width:
            raise ValueError("supply exactly one value per label")
        return self._write(values)

    def _write(self, values):
        old = self._previous
        if values == old:
            return self._answer
        try:
            # Two probes predict cost only. Every branch covers the whole row.
            i = self._width // 3
            dense = old is None or (values[i] != old[i] and values[-1] != old[-1])
            if dense or not self._fragments:
                reply = self._full(values, try_integer=dense and old is not None)
            elif self._groups is not None and not self._scattered:
                reply = self._patch_groups(old, values)
            else:
                parts = self._parts
                edits = compress(self._locations, map(ne, old, values))
                if self._scattered:
                    edits = list(edits)
                    self._scattered = len(edits) * _GROUP > self._width
                    self._pages = None
                for i, slot in edits:
                    v = values[i]
                    parts[slot] = str(v) if type(v) is int else "null" if v is None else _quote(v)
                reply = "".join(parts).encode("ascii")
            self._previous = values
            self._answer = reply
        except BaseException:
            self.clear()
            raise
        return reply

    def _full(self, values, try_integer):
        row = self._order(values) if self._order else values
        parts = self._parts
        self._pages = None
        self._scattered = False
        if try_integer and type(row[0]) is int and type(row[-1]) is int:
            template = self._template
            if template is None:
                # JSON-escaped labels contain no raw NUL. Protect every literal
                # percent before inserting the conversion markers.
                labels = "\0".join(parts[::2]).replace("%", "%%")
                self._template = template = labels.replace("\0", "%d").encode("ascii")
            try:
                answer = template % row
            except TypeError:
                # A valid str or None in any interior position rejects %d.
                pass
            else:
                if self._fragments:
                    parts[1::2] = [""] * self._width
                self._fragments = False
                return answer

        strings = row and type(row[0]) is str and type(row[-1]) is str
        if strings:
            try:
                parts[1::2] = map(_quote, row)
            except TypeError:
                strings = False
        if not strings:
            parts[1::2] = [
                str(v) if type(v) is int else "null" if v is None else _quote(v)
                for v in row
            ]
        self._fragments = True
        return "".join(parts).encode("ascii")

    def _patch_groups(self, old, values):
        parts = self._parts
        pages = self._pages
        if pages is None:
            self._pages = pages = [None] * ((len(parts) + _PAGE - 1) // _PAGE)
        active = 0
        for section, locations in self._groups:
            prev, new = old[section], values[section]
            if prev != new:
                active += 1
                for i, slot in compress(locations, map(ne, prev, new)):
                    v = values[i]
                    parts[slot] = str(v) if type(v) is int else "null" if v is None else _quote(v)
                    pages[slot // _PAGE] = None

        # A scattered edit can touch almost every page. Try a flat pass next.
        self._scattered = active * 2 > len(self._groups)
        for i, chunk in enumerate(pages):
            if chunk is None:
                start = i * _PAGE
                pages[i] = "".join(parts[start:start + _PAGE]).encode("ascii")
        return b"".join(pages)
