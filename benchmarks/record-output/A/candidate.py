"""Encode sorted JSON snapshots, caching a whole row per current name."""

from json import JSONEncoder


class _Encoder:
    __slots__ = ("_versions", "_rows", "_output", "_dump")

    def __init__(self):
        self._versions = {}
        self._rows = {}
        self._output = b"[]\n"
        # Payloads are finite JSON trees. Their dictionary order is significant.
        self._dump = JSONEncoder(
            ensure_ascii=True,
            separators=(",", ":"),
            allow_nan=False,
            check_circular=False,
        ).encode

    def encode(self, table: dict[str, int], values: dict[int, object]) -> bytes:
        previous = self._versions
        if table == previous:
            return self._output

        cached = self._rows
        dump = self._dump
        if table.keys() == previous.keys():
            # Assigning an existing key preserves the sorted insertion order.
            rows = cached.copy()
            for name, version in table.items():
                if previous[name] != version:
                    rows[name] = dump((name, values[version])).encode("ascii")
        else:
            rows = {}
            for name in sorted(table):
                version = table[name]
                # A missing key gives None, distinct from every ID including 0.
                if previous.get(name) == version:
                    rows[name] = cached[name]
                else:
                    rows[name] = dump((name, values[version])).encode("ascii")

        output = b"".join((b"[", b",".join(rows.values()), b"]\n"))
        # The caller may edit the same dictionaries before the next call.
        self._versions, self._rows, self._output = table.copy(), rows, output
        return output


def make():
    """Return a fresh encoder for one stream of versioned snapshots."""
    return _Encoder()
