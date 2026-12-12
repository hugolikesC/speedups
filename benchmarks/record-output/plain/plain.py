"""Encode complete, sorted JSON snapshots from mutable ordinary Python data."""
from json import JSONEncoder
from marshal import dumps
from operator import itemgetter
import sys

_JSON = JSONEncoder(ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode
_NATIVE = sys.implementation.name == "cpython"


def _key(group):
    # No references to caller-owned mutable containers survive this function.
    # A tuple of long immutable strings is already an exact comparison key.
    if type(group[0]) is str and len(group[0]) >= 64 and all(type(v) is str for v in group):
        return group
    if _NATIVE:
        try:
            return dumps(group, 2)
        except (ValueError, OverflowError):
            pass
    return _JSON(group)


def _width(values):
    # Estimate the cost of redoing a group from at most four initial values.
    if len(values) <= 8:
        return len(values)
    sample = _key(values[:4])
    size = sum(map(len, sample)) if type(sample) is tuple else len(sample)
    cap = 12 if len(values) >= 96 else 8
    return max(4, min(cap, 4 * 768 // size))


def _full(names, values):
    return (_JSON(list(zip(names, values))) + "\n").encode("ascii")


class _Encoder:
    def __init__(self):
        self._reset()

    def _reset(self):
        self.names = ()
        self.get = None
        self.width = 0
        self.probe = None
        self.keys = ()
        self.parts = ()
        self.wire = None

    def _direct(self, names, get, values, offset=0):
        # This sample only controls when to attempt caching again.
        stride = max(1, len(names) // 8)
        offset %= stride
        probe = offset, _key(values[offset::stride])
        wire = _full(names, values)
        self._reset()
        self.names, self.get, self.probe = names, get, probe
        return wire

    def encode(self, snapshot: dict[str, object]) -> bytes:
        """Encode every row. Caller-owned containers may change between calls."""
        n = len(snapshot)
        if not n:
            self._reset()
            return b"[]\n"

        # Equal size and successful lookup of all previous names prove the
        # name set is unchanged, even if insertion order was rearranged.
        names, get = self.names, self.get
        moved = n != len(names)
        if not moved:
            try:
                values = get(snapshot)
            except KeyError:
                moved = True
        if moved:
            names = tuple(sorted(snapshot))
            get = itemgetter(*names)
            values = get(snapshot)
        if n == 1:
            values = (values,)  # itemgetter returns a scalar for one key.

        # Layout changes and widespread edits favor a single serialization.
        if moved and self.names:
            return self._direct(names, get, values)
        if self.probe is not None:
            offset, probe = self.probe
            if _key(values[offset::max(1, n // 8)]) != probe:
                return self._direct(names, get, values, offset + 1)

        old = self.keys
        width = self.width if old else _width(values)
        starts = range(0, n, width)
        keys, changed = [], []
        early = max(4, (len(starts) + 3) // 4)
        for i, start in enumerate(starts):
            key = _key(values[start:start + width])
            keys.append(key)
            if not old or old[i] != key:
                changed.append(i)
                if old and i + 1 == early == len(changed):
                    return self._direct(names, get, values)
        if not changed:
            return self.wire
        if old and len(starts) > 1 and 3 * len(changed) > 2 * len(starts):
            return self._direct(names, get, values)

        if len(starts) == 1:
            wire = _full(names, values)
            parts = ()
        else:
            if old:
                parts = self.parts.copy()
            else:
                parts = [b","] * (2 * len(starts) + 1)
                parts[0], parts[-1] = b"[", b"]\n"
            for i in changed:
                group = slice(starts[i], starts[i] + width)
                rows = list(zip(names[group], values[group]))
                parts[2 * i + 1] = _JSON(rows)[1:-1].encode("ascii")
            wire = b"".join(parts)

        self.names, self.get, self.width = names, get, width
        self.keys, self.parts, self.wire = keys, parts, wire
        self.probe = None
        return wire


def make():
    """Start a new single-caller stream."""
    return _Encoder()
