"""Encode sorted byte-keyed snapshots while retaining only the latest generation."""
import json

_ENCODE = json.JSONEncoder(ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode


def _fill(cache, missing, values):
    """Encode distinct new answers together to amortize encoder startup."""
    n = len(missing)
    if not n:
        return
    if n == 1:
        key = next(iter(missing))
        cache[key] = _ENCODE(values[key]).encode("ascii")
        return

    batch = [False] * (2 * n - 1)
    batch[::2] = [values[key] for key in missing]
    pieces = _ENCODE(batch).encode("ascii").split(b",false,", n)
    # A string may also contain the marker. Such occurrences cannot overlap
    # a real separator (see README), so an extra piece detects a collision.
    if len(pieces) == n:
        pieces[0] = pieces[0][1:]
        pieces[-1] = pieces[-1][:-1]
    else:
        pieces = [_ENCODE(value).encode("ascii") for value in batch[::2]]
    cache.update(zip(missing, pieces))


class RowCache:
    """Reuse encoded answers by stable byte ID and row prefixes by raw byte path.

    Values are immutable JSON arrays, strings, non-Boolean integers or None.
    Within one instance each ID must always mean the same answer.
    """

    def __init__(self):
        self._reset()

    def _reset(self):
        self._table = {}
        self._payloads = {}
        self._positions = {}
        self._parts = []
        self._wire = b"[]\n"

    def encode(self, table: dict[bytes, bytes], values: dict[bytes, object]) -> bytes:
        """Return one compact JSON array, sorted by path, with a final LF."""
        old = self._table
        if table == old:
            return self._wire
        if not table:
            self._reset()
            return self._wire

        changed = None
        if len(table) == len(old):
            try:
                changed = [(p, key) for p, key in table.items() if old[p] != key]
            except KeyError:
                pass  # Same count, different paths.

        if changed is not None:
            positions = self._positions
            parts = self._parts.copy()
            payloads = self._payloads.copy()
            gone = {old[p] for p, _ in changed}
            gone.difference_update(table.values())  # An alias may retain an old ID.
            for key in gone:
                del payloads[key]
            missing = dict.fromkeys(key for _, key in changed if key not in payloads)
            _fill(payloads, missing, values)
            for path, key in changed:
                parts[positions[path]] = payloads[key]
        else:
            active = dict.fromkeys(table.values())
            known = self._payloads
            if known:
                payloads = {key: known[key] for key in active if key in known}
                missing = [key for key in active if key not in known]
            else:
                payloads, missing = {}, active
            _fill(payloads, missing, values)

            # Odd slots contain payloads. Each preceding slot opens a row,
            # closing the previous row first unless this is the first path.
            positions = {}
            parts = [b""] * (2 * len(table) + 1)
            parts[-1] = b"]]\n"
            for i, path in enumerate(sorted(table)):
                slot = 2 * i + 1
                positions[path] = slot
                before = self._positions.get(path)
                if before and before > 1 and i:
                    prefix = self._parts[before - 1]
                else:
                    prefix = (b'],["' if i else b'[["') + path.hex().encode("ascii") + b'",'
                parts[slot - 1] = prefix
                parts[slot] = payloads[table[path]]

        wire = b"".join(parts)
        self._table = table.copy()  # A caller can edit and resubmit the same dict.
        self._payloads = payloads
        self._positions = positions
        self._parts = parts
        self._wire = wire
        return wire
