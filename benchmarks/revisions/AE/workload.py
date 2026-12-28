"""Counts of vacant slots and fifteen priority stock codes in binary snapshots."""

from random import Random


_CODES = range(16)
_BLOCK = 4096
_PIECE = 256


def scan(data):
    return tuple(data.count(code) for code in _CODES)


def merge(left, right):
    return tuple(a + b for a, b in zip(left, right))


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    def slot():
        group = pick(4)
        if group == 0:
            return 0
        if group == 1:
            return 1 + pick(15)
        return 16 + pick(240)

    def stock(size):
        return bytearray(slot() for _ in range(size))

    inventory = stock(65536 + pick(32768))
    documents = [bytes(inventory)]
    events = (["poll"] * 34 + ["fix"] * 14 + ["spread"] * 6
              + ["insert"] * 3 + ["delete"] * 3 + ["batch"] * 2 + ["reload"])
    while events:
        event = events.pop(pick(len(events)))
        size = len(inventory)
        if event in ("fix", "spread"):
            # One correction in each of several disjoint regions.
            regions = 1 if event == "fix" else 2 + pick(5)
            width = size // regions
            for region in range(regions):
                i = region * width + pick(width)
                code = inventory[i]
                if code < 16:
                    inventory[i] = (code + 1 + pick(255)) % 256
                else:
                    inventory[i] = pick(16)
        elif event == "insert":
            i = pick(size + 1)
            inventory[i:i] = stock(1 + pick(1024))
        elif event == "delete":
            count = 1 + pick(1024)
            i = pick(size - count + 1)
            del inventory[i:i + count]
        elif event == "batch":
            count = size // 4 + pick(size // 2)
            i = pick(size - count + 1)
            inventory[i:i + count] = stock(count)
        elif event == "reload":
            inventory = stock(65536 + pick(32768))
        # A poll also delivers a fresh, immutable copy.
        documents.append(bytes(inventory))
    return {"byte-inventory": (scan, merge, documents)}


def _unmatched(old, new, width):
    """Remove equal aligned blocks from a pair of equal-length strings."""
    removed, added = [], []
    for i in range(0, len(new), width):
        block = old[i:i + width]
        if not new.startswith(block, i):
            removed.append(block)
            added.append(new[i:i + width])
            if 2 * len(removed) * width >= len(new):
                # Abandon this pass. The original pair has the same delta.
                return old, new
    return b"".join(removed), b"".join(added)


def _changes(old, new):
    """Return fragments whose count difference equals the whole update."""
    if len(old) == len(new):
        if len(new) > 2 * _BLOCK:
            before, after = _unmatched(old, new, _BLOCK)
            if len(before) == len(new):
                return old, new
            old, new = before, after
        return _unmatched(old, new, _PIECE)

    # Different lengths: trim disjoint equal ends from opposite directions.
    start, a, b = 0, len(old), len(new)
    for step in (_BLOCK, _PIECE):
        limit = min(a, b)
        while start + step <= limit and new.startswith(old[start:start + step], start):
            start += step
        while start + step <= limit and new.endswith(old[a - step:a], 0, b):
            a -= step
            b -= step
            limit -= step
    if (a - start) + (b - start) >= len(new):
        return old, new
    return old[start:a], new[start:b]


class _Inventory:
    __slots__ = ("_scan", "_data", "_counts")

    def __init__(self, full_scan):
        self._scan = full_scan
        self._data = None
        self._counts = None

    def apply(self, data):
        old = self._data
        if data == old:
            return self._counts
        if old is None:
            counts = self._scan(data)
        else:
            before, after = _changes(old, data)
            if len(before) + len(after) >= len(data):
                counts = self._scan(data)
            else:
                counts = tuple(total - before.count(code) + after.count(code)
                               for code, total in enumerate(self._counts))
        self._data, self._counts = data, counts
        return counts


def special(scan, merge):
    """Specialist for this inventory's ordered tuple of additive counts."""
    return _Inventory(scan)
