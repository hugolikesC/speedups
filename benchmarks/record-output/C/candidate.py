"""Encode a stream of versioned snapshots with lazy, exact JSON row reuse."""

from json import JSONEncoder


# Finite JSON trees need no cycle detection. Tuples encode as arrays.
_dump = JSONEncoder(ensure_ascii=True, separators=(",", ":"),
                    allow_nan=False, check_circular=False).encode
_BOUNDARY = b'],["'


def _split(data, count):
    """Recover the interiors of count nonempty [name, value] rows."""
    # Every real boundary contains this pattern, which cannot overlap itself.
    # One extra split detects any occurrence inside a name or payload.
    parts = data.split(_BOUNDARY, count)
    if len(parts) != count:
        return None
    suffix = 3 if data.endswith(b"\n") else 2
    parts[0] = parts[0][3:]          # remove [["
    parts[-1] = parts[-1][:-suffix]  # remove ]] and any final LF
    return parts


def _tagged(pairs):
    """Batch encode even if the data contains row-shaped nested arrays."""
    # An unescaped empty string followed by a float cannot be supplied by
    # these JSON inputs. Markers live only in this temporary encoding.
    packed = [("", 0.5)] * (2 * len(pairs) - 1)
    packed[::2] = pairs
    return _dump(packed).encode("ascii")[3:-2].split(b'],["",0.5],["')


class _Encoder:
    __slots__ = ("_before", "_order", "_rows", "_result", "_marked", "_cursor")

    def __init__(self):
        self._before = {}
        self._order = []
        self._rows = None
        self._result = b"[]\n"
        self._marked = False
        self._cursor = 0

    def _full(self, table, values):
        order = self._order if self._before.keys() == table.keys() else sorted(table)
        text = _dump([(k, values[table[k]]) for k in order])
        self._result = (text + "\n").encode("ascii")
        self._order = order
        self._before = table.copy()
        self._rows = None
        self._marked = False
        return self._result

    def _patch(self, rows, dirty, table, values):
        if len(dirty) < 3:
            for k in dirty:
                rows[k] = _dump((k, values[table[k]]))[2:-1].encode("ascii")
            return
        pairs = [(k, values[table[k]]) for k in dirty]
        changed = None
        if not self._marked:
            changed = _split(_dump(pairs).encode("ascii"), len(pairs))
        if changed is None:
            self._marked = True
            changed = _tagged(pairs)
        rows.update(zip(dirty, changed))

    def encode(self, table, values):
        before = self._before
        if before == table:
            return self._result
        n, old = len(table), len(before)
        if not n:
            self.__init__()
            return self._result
        if n < 8 or not old or old > 2 * n:
            return self._full(table, values)

        # Allow more dirty rows when the preceding snapshot was expensive.
        width = len(self._result) // old
        if width < 32:
            budget = n // 4
        elif width < 96:
            budget = n // 2
        else:
            budget = 2 * n // 3
        if n - old > budget:
            return self._full(table, values)

        # Rotate three probes. Cold, tiny rows need stronger evidence of reuse.
        # A probe can only request a full dump, never authorize a cache hit.
        order = self._order
        i = self._cursor = (self._cursor + old // 5 + 1) % old
        step = old // 3
        a, b, c = order[i], order[i - step], order[i - 2 * step]
        if width < 32 and self._rows is None:
            if (table.get(a) != before[a] or table.get(b) != before[b]
                    or table.get(c) != before[c]):
                return self._full(table, values)
        elif (table.get(a) != before[a] and table.get(b) != before[b]
              and table.get(c) != before[c]):
            return self._full(table, values)

        dirty = [k for k, v in table.items() if before.get(k) != v]
        if len(dirty) > budget:
            return self._full(table, values)

        rows = self._rows
        if rows is None:
            parts = _split(self._result, old)
            if parts is None:
                # Previous IDs might be gone. Seed only from current data.
                order = sorted(table)
                rows = {}
                dirty = order
                self._marked = True
            else:
                rows = dict(zip(order, parts))
        self._patch(rows, dirty, table, values)

        # The updated map contains the union of old and current keys.
        # Either size mismatch catches additions, deletions and renames.
        if len(order) != n or len(rows) != n:
            order = sorted(table)
            rows = {k: rows[k] for k in order}
        self._result = b"".join((b'[["', _BOUNDARY.join(rows.values()), b']]\n'))
        self._order = order
        self._before = table.copy()
        self._rows = rows
        return self._result


def make():
    """Create an isolated encoder for one stream."""
    return _Encoder()
