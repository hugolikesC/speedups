"""Repair sorted JSON snapshots by copying spans of unchanged rows."""

from bisect import bisect_left
from itertools import accumulate, compress
from json import JSONEncoder
from operator import itemgetter, ne


# The input contract excludes cycles. Tuple rows encode as JSON arrays.
_dump = JSONEncoder(ensure_ascii=True, separators=(",", ":"), allow_nan=False,
                    check_circular=False).encode


def _row(key, value):
    return _dump((key, value)).encode("ascii")


def _document(rows):
    return (_dump(rows) + "\n").encode("ascii")


def _bodies(document, count):
    # A row body omits the opening bracket and quote, and the final
    # bracket. Every row boundary has this non-overlapping marker.
    parts = document.split(b'],["', count)
    if len(parts) != count:
        return None  # There was at least one additional nested marker.
    parts[0] = parts[0][3:]      # remove [["
    parts[-1] = parts[-1][:-3]  # remove ]] and the line feed
    return parts


def _encode_bodies(names, ids, values, indices):
    if not indices:
        return ()
    if len(indices) == 1:
        i = indices[0]
        return (_dump((names[i], values[ids[i]]))[2:-1].encode("ascii"),)
    entries = [(names[i], values[ids[i]]) for i in indices]
    parts = _bodies(_document(entries), len(entries))
    if parts is None:
        # Isolate each row if a nested array contains the marker.
        return [_dump(entry)[2:-1].encode("ascii") for entry in entries]
    return parts


def _changes(old, new):
    return list(compress(range(len(old)), map(ne, old, new)))


class _Encoder:
    __slots__ = ("names", "pick", "ids", "data", "widths", "starts", "quoted")

    def __init__(self):
        self.quoted = None
        self.names = []
        self.pick = None
        self.ids = ()
        self.data = b"[]\n"
        self.widths = self.starts = None

    def _set_names(self, names):
        self.quoted = None
        self.names = names
        self.pick = itemgetter(*names) if len(names) > 1 else None

    def _project(self, table):
        return self.pick(table) if self.pick else (table[self.names[0]],)

    def _build(self, ids, values, index=False):
        if index:
            # The previous document had ambiguous row markers.
            rows = [_row(k, values[v]) for k, v in zip(self.names, ids)]
            self.widths = [len(row) + 1 for row in rows]
            self.starts = list(accumulate(self.widths, initial=1))
            self.data = b"[" + b",".join(rows) + b"]\n"
        else:
            rows = list(zip(self.names, map(values.__getitem__, ids)))
            self.data = _document(rows)
            self.widths = self.starts = None

    def _index(self):
        if self.starts is not None:
            return True
        parts = _bodies(self.data, len(self.names))
        if parts is None:
            return False
        # Count the two opening bytes, closing bracket and one separator.
        # The final virtual separator makes starts[-1] point to the LF.
        self.widths = [len(part) + 4 for part in parts]
        self.starts = list(accumulate(self.widths, initial=1))
        return True

    def _repair(self, ids, values, changes):
        # Probe the endpoints to decide whether to build a reverse index.
        # Every actual reuse requires an exact, independent ID lookup.
        positions = {}
        fresh = changes
        if (len(changes) > 1 and len(self.data) >= 64 * len(changes)
                and (ids[changes[0]] in self.ids or ids[changes[-1]] in self.ids)):
            positions = dict(zip(self.ids, range(len(self.ids))))
            fresh = [i for i in changes if ids[i] not in positions]

        if 2 * len(fresh) >= len(ids):
            self._build(ids, values)
            return
        if not self._index():
            self._build(ids, values, index=True)
            return

        data, starts, widths = self.data, self.starts, self.widths
        view = memoryview(data)
        names = self.names
        if positions and self.quoted is None:
            self.quoted = list(map(len, map(_dump, names)))
        quoted = self.quoted
        encoded = iter(_encode_bodies(names, ids, values, fresh))

        pieces = []
        cursor = 0
        resized = False
        for i in changes:
            # Omit the initial [" and the final bracket of this row.
            start = starts[i] + 2
            stop = starts[i + 1] - 2
            src = positions.get(ids[i])
            if src is None:
                body = next(encoded)
            else:
                # Replace only the value. Escaping can change name length.
                start += quoted[i]
                source = starts[src] + 2 + quoted[src]
                body = view[source:starts[src + 1] - 2]
            delta = len(body) - (stop - start)
            if delta:
                widths[i] += delta
                resized = True
            elif data.startswith(body, start):
                continue
            pieces.append(view[cursor:start])
            pieces.append(body)
            cursor = stop
        if pieces:
            pieces.append(view[cursor:])
            self.data = b"".join(pieces)
        if resized:
            self.starts = list(accumulate(widths, initial=1))

    def _edits(self, table):
        # Work in the old name order. None marks a deleted name.
        n = len(self.names)
        if 4 * abs(len(table) - n) >= n:
            return None
        probe = tuple(map(table.get, self.names))
        changes = _changes(self.ids, probe)
        if 4 * len(changes) >= n:
            return None
        added = len(table) - n + sum(probe[i] is None for i in changes)
        if 4 * (len(changes) + added) >= n:
            return None
        # (old position, rows consumed, key, new ID). Insertions at
        # the same position sort before a removal or replacement.
        edits = [(i, 1, self.names[i], probe[i]) for i in changes]
        if added:
            for key in table.keys() - self.names:
                edits.append((bisect_left(self.names, key), 0, key, table[key]))
            edits.sort()
        return edits

    def _splice(self, edits, values):
        view, starts = memoryview(self.data), self.starts
        names, ids, widths = [], [], []
        pieces = [b"["]
        cursor = 0
        # A final empty edit flushes any unchanged suffix.
        edits.append((len(self.names), 0, None, None))
        for i, consumed, key, version in edits:
            if i > cursor:
                pieces.extend((view[starts[cursor]:starts[i] - 1], b","))
                names.extend(self.names[cursor:i])
                ids.extend(self.ids[cursor:i])
                widths.extend(self.widths[cursor:i])
            if version is not None:
                row = _row(key, values[version])
                pieces.extend((row, b","))
                names.append(key)
                ids.append(version)
                widths.append(len(row) + 1)
            cursor = i + consumed
        pieces[-1] = b"]\n"
        self.data = b"".join(pieces)
        self._set_names(names)
        self.ids = tuple(ids)
        self.widths = widths
        self.starts = list(accumulate(widths, initial=1))

    def encode(self, table, values):
        """Return a complete ASCII document, including one final line feed."""
        n = len(table)
        if not n:
            self.__init__()
            return self.data

        if n == len(self.names):
            try:
                ids = self._project(table)
            except KeyError:
                pass  # A rename changed the set without changing its size.
            else:
                if ids == self.ids:
                    return self.data
                self._repair(ids, values, _changes(self.ids, ids))
                self.ids = ids
                return self.data

        edits = self._edits(table)
        if edits is not None and self._index():
            self._splice(edits, values)
        else:
            self._set_names(sorted(table))
            self.ids = self._project(table)
            self._build(self.ids, values, index=edits is not None)
        return self.data


def make():
    """Start one independent stream. Repeated IDs must have fixed JSON."""
    return _Encoder()
