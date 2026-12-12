"""Exact compact ASCII JSON from a versioned snapshot."""

import json
from bisect import bisect_left
from itertools import compress
from operator import itemgetter, ne


# Acyclic JSON needs no cycle markers. Reuse the standard library's compact
# encoder for individual values as well as complete batches.
_json = json.JSONEncoder(ensure_ascii=True, allow_nan=False, check_circular=False,
                         separators=(",", ":"))
_quote = json.encoder.encode_basestring_ascii
try:
    _writer = json.encoder.c_make_encoder(
        None, _json.default, _quote, None, ":", ",", False, False, False)
except (AttributeError, TypeError):
    _writer = None


def _dump(value):
    if _writer is None:
        return _json.encode(value)
    return "".join(_writer(value, 0))


def _value(value):
    if type(value) is str:
        return _quote(value)
    if type(value) is int:
        return str(value)
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    return _dump(value)


def _layout(names):
    # Row openings start with ],[ except the first, which starts with [[.
    parts = [""] * (2 * len(names) + 1)
    parts[:-1:2] = ["],[" + _quote(k) + "," for k in names]
    parts[0] = "[" + parts[0][2:]
    parts[-1] = "]]\n"
    return parts


def _realign(names, old, parts, table, delta):
    """Splice a few name edits and return versions aligned to the new names."""
    ids = list(old)
    dropped = {}
    parts[0] = "]," + parts[0][1:]  # Temporarily use the same delimiter everywhere.
    for key in delta:
        if key not in table:
            i = bisect_left(names, key)
            dropped[ids.pop(i)] = parts[2 * i + 1]
            del names[i], parts[2 * i:2 * i + 2]
    for key in delta:
        if key in table:
            i = bisect_left(names, key)
            names.insert(i, key)
            version = table[key]
            payload = dropped.get(version)
            # None is outside both the version and serialized payload domains.
            ids.insert(i, version if payload is not None else None)
            parts[2 * i:2 * i] = ["],[" + _quote(key) + ",", payload]
    parts[0] = "[" + parts[0][2:]
    return tuple(ids)


def _patch(parts, changed, ids, old, values):
    # A first edit that looks like a move or copy suggests indexing fragments.
    # The probe only selects an algorithm. Reuse always requires the exact ID.
    first = ids[changed[0]]
    if len(changed) < 3 or (first != ids[changed[-1]] and first not in old):
        for i in changed:
            parts[2 * i + 1] = _value(values[ids[i]])
        return

    pool = dict(zip(old, parts[1::2]))
    for i in changed:
        version = ids[i]
        payload = pool.get(version)
        if payload is None:
            pool[version] = payload = _value(values[version])
        parts[2 * i + 1] = payload


class _Snapshot:
    __slots__ = ("names", "pick", "ids", "parts", "output")

    def __init__(self):
        self.names = []
        self.pick = None
        self.ids = ()
        self.parts = None
        self.output = b"[]\n"

    def _prepare(self, ids, old, aligned, values):
        n = len(ids)
        parts = self.parts
        if aligned and parts is not None:
            changed = list(compress(range(n), map(ne, old, ids)))
            if 3 * len(changed) <= 2 * n:
                if changed:
                    _patch(parts, changed, ids, old, values)
                return parts

        # Compare distinct versions, including moves and many-to-one copies.
        needed = set(ids)
        mostly_distinct = 4 * len(needed) > 3 * n
        if old and not aligned and mostly_distinct and len(self.output) < 48 * len(old):
            # For narrow rows, rebuilding every escaped opening can dominate.
            return None
        new = needed.difference(old) if old else needed
        if old and 3 * len(new) >= 2 * n:
            return None
        if old and parts is None and mostly_distinct and 3 * len(new) >= n:
            # Require stronger reuse before rebuilding a discarded table.
            return None

        if parts is None:
            parts = _layout(self.names)
            if len(needed) == n:
                parts[1::2] = [_value(values[x]) for x in ids]
                return parts
            pool = {x: _value(values[x]) for x in needed}
        else:
            pool = dict(zip(old, parts[1::2]))
            for x in new:
                pool[x] = _value(values[x])
            if not aligned:
                parts = _layout(self.names)
        parts[1::2] = map(pool.__getitem__, ids)
        return parts

    def encode(self, table, values):
        n = len(table)
        old = self.ids
        if not n:
            if old:
                self.__init__()
            return self.output

        ids = None
        if n == len(old):
            try:
                ids = self.pick(table)
            except KeyError:
                pass
            else:
                if ids == old:
                    return self.output

        aligned = ids is not None
        if not aligned:
            if self.parts is not None and abs(n - len(old)) <= 8:
                delta = set(self.names).symmetric_difference(table)
                if len(delta) <= 8:
                    old = _realign(self.names, old, self.parts, table, delta)
                    aligned = True
            if not aligned:
                self.names = sorted(table)
            if n == 1:
                self.pick = lambda mapping, key=self.names[0]: (mapping[key],)
            else:
                self.pick = itemgetter(*self.names)
            ids = self.pick(table)

        self.parts = self._prepare(ids, old, aligned, values)
        self.ids = ids
        if self.parts is None:
            rows = list(zip(self.names, map(values.__getitem__, ids)))
            self.output = (_dump(rows) + "\n").encode("ascii")
        else:
            self.output = "".join(self.parts).encode("ascii")
        return self.output


def make():
    """Start an independent stream with no cached rows."""
    return _Snapshot()
