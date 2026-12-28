"""Encode complete sorted JSON replies from versioned records."""
from __future__ import annotations

from bisect import bisect_left
from itertools import compress
from json import JSONEncoder
from operator import itemgetter, ne

# Use the public standard-library encoder, including its normal cycle check.
_dump = JSONEncoder(ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode


def _value(value):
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
    # Alternate row openings with payloads. The opening of every row after
    # the first includes the previous closing bracket and a comma.
    parts = [""] * (2 * len(names) + 1)
    parts[:-1:2] = ["],[" + _dump(k) + "," for k in names]
    parts[0] = "[" + parts[0][2:]
    parts[-1] = "]]\n"
    return parts


def _realign(names, previous, parts, table, edits):
    """Splice a handful of inserted or removed names into a sorted layout."""
    ids = list(previous)
    moved = {}
    parts[0] = "]," + parts[0][1:]  # Give all rows the same prefix during edits.
    for name in edits:
        if name not in table:
            i = bisect_left(names, name)
            moved[ids.pop(i)] = parts[2 * i + 1]
            del names[i], parts[2 * i:2 * i + 2]
    for name in edits:
        if name in table:
            i = bisect_left(names, name)
            names.insert(i, name)
            version = table[name]
            payload = moved.get(version)
            # None marks a new slot. Both a legal version and an encoded
            # JSON null are distinct from the sentinel.
            ids.insert(i, version if payload is not None else None)
            parts[2 * i:2 * i] = ["],[" + _dump(name) + ",", payload]
    parts[0] = "[" + parts[0][2:]
    return tuple(ids)


def _patch(parts, changed, ids, old, values):
    i = changed[0]
    first = ids[i]
    if len(changed) == 1:
        parts[2 * i + 1] = _value(values[first])
        return

    # Look for a move before paying to index the entire previous snapshot.
    # Always index this patch's new encodings, even when the probe misses.
    reuse = len(changed) >= 3 and (first == ids[changed[-1]] or first in old)
    known = dict(zip(old, parts[1::2])) if reuse else {}
    for i in changed:
        version = ids[i]
        payload = known.get(version)
        if payload is None:
            known[version] = payload = _value(values[version])
        parts[2 * i + 1] = payload


class SnapshotEncoder:
    """Serialize full snapshots while reusing unchanged names and encoded values.

    Use one instance per stream with stable nonnegative integer versions.
    An ID must always mean the same serialized payload, including dict order.
    Multiple names can share an ID. Use clear() before reassigning IDs.
    Reusing an ID for changed content can silently return an old answer.

    Inputs are plain dicts and ordinary, acyclic JSON values. Use str keys,
    no floats, and a single caller. Do not change inputs during a call.
    Old replies remain valid. Only current names, IDs and encodings survive.
    """

    __slots__ = ("_names", "_pick", "_ids", "_parts", "_output")

    def __init__(self):
        self.clear()

    def clear(self) -> None:
        """Discard all saved names, versions and output bytes."""
        self._names = []
        self._pick = None
        self._ids = ()
        self._parts = None
        self._output = b"[]\n"

    def _prepare(self, ids, previous, aligned, values):
        parts = self._parts
        n = len(ids)
        if aligned and parts is not None:
            changed = list(compress(range(n), map(ne, previous, ids)))
            if 3 * len(changed) <= 2 * n:
                if changed:
                    _patch(parts, changed, ids, previous, values)
                return parts

        # Widespread changes can make one batch encoding cheaper than building
        # fragments. Require more reuse before rebuilding a discarded layout.
        needed = set(ids)
        mostly_distinct = 4 * len(needed) > 3 * n
        if previous and not aligned and mostly_distinct and len(self._output) < 48 * len(previous):
            return None
        new = needed.difference(previous) if previous else needed
        if previous and 3 * len(new) >= 2 * n:
            return None
        if previous and parts is None and mostly_distinct and 3 * len(new) >= n:
            return None

        if parts is None:
            parts = _layout(self._names)
            if len(needed) == n:
                parts[1::2] = [_value(values[v]) for v in ids]
                return parts
            known = {v: _value(values[v]) for v in needed}
        else:
            known = dict(zip(previous, parts[1::2]))
            for v in new:
                known[v] = _value(values[v])
            if not aligned:
                parts = _layout(self._names)
        parts[1::2] = map(known.__getitem__, ids)
        return parts

    def encode(self, table: dict[str, int], values: dict[int, object]) -> bytes:
        """Return ASCII JSON for [[name, payload], ...] in str order, then LF.

        Supply every name and its version in table. The values dict covers
        current versions. A failure clears the cache before propagating.
        """
        try:
            return self._encode(table, values)
        except BaseException:
            # The fast path updates slots in place. Forget even a partial edit.
            self.clear()
            raise

    def _encode(self, table, values):
        n = len(table)
        old = self._ids
        if not n:
            if old:
                self.clear()
            return self._output

        ids = None
        if n == len(old):
            try:
                ids = self._pick(table)
            except KeyError:
                pass
            else:
                if ids == old:
                    return self._output

        aligned = ids is not None
        if not aligned:
            if self._parts is not None and abs(n - len(old)) <= 8:
                delta = set(self._names).symmetric_difference(table)
                if len(delta) <= 8:
                    old = _realign(self._names, old, self._parts, table, delta)
                    aligned = True
            if not aligned:
                self._names = sorted(table)
            if n == 1:
                self._pick = lambda mapping, key=self._names[0]: (mapping[key],)
            else:
                self._pick = itemgetter(*self._names)
            ids = self._pick(table)

        self._parts = self._prepare(ids, old, aligned, values)
        self._ids = ids
        if self._parts is None:
            rows = list(zip(self._names, map(values.__getitem__, ids)))
            self._output = (_dump(rows) + "\n").encode("ascii")
        else:
            self._output = "".join(self._parts).encode("ascii")
        return self._output
