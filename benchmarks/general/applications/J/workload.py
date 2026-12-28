"""A status board fed by complete snapshots of a factory's work orders."""

from random import Random


_NAME = "Factory work order status board"
_MARKERS = (b"|Q\n", b"|R\n", b"|H\n", b"|I\n", b"|D\n", b"|X\n")
_BLOCK = 1024
_ZERO = (0, 0, 0, 0, 0, 0, 0)


def cases(seed):
    """Generate a starting export and 23 successive polls of the same board."""
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def choose(options):
        return options[pick(len(options))]

    families = (b"PIN", b"CAM", b"CAP", b"CLP", b"HUB", b"LUG")
    starts = b"Q" * 22 + b"R" * 3 + b"H" * 4 + b"I" * 5 + b"D" * 63 + b"X" * 3
    moves = {
        ord("Q"): b"RRRRRHX",
        ord("R"): b"IIIIH",
        ord("H"): b"QQRRX",
        ord("I"): b"DDDDR",
    }
    rows = []
    active = []

    def add(status):
        index = len(rows)
        if status in moves:
            active.append(index)
        rows.append(b"WO%06d|WC%02d|%s-%03d|%04d|%c\n" % (
            351000 + index, 1 + pick(32), choose(families), pick(1000),
            1 + pick(480), status,
        ))

    for _ in range(1200):
        add(choose(starts))
    snapshots = [b"".join(rows)]
    for _ in range(23):
        for _ in range(pick(5)):
            if not active or pick(12) == 0:
                add(ord("Q"))
                continue
            pos = pick(len(active))
            index = active[pos]
            row = rows[index]
            if pick(8) == 0:
                head, _, tail = row.rsplit(b"|", 2)
                rows[index] = head + b"|%04d|" % (1 + pick(480)) + tail
            else:
                status = choose(moves[row[-2]])
                rows[index] = row[:-2] + bytes((status, 10))
                if status not in moves:
                    active.pop(pos)
        snapshots.append(b"".join(rows))
    return {_NAME: tuple(snapshots)}


def _counts(data, limit):
    # A block may include two extra bytes to finish markers that start in it.
    lines = data.count(10, 0, limit)
    return (lines,) + tuple(data.count(marker) for marker in _MARKERS)


def scan(data):
    """Return line and status counts together with two bytes from either end."""
    return _counts(data, len(data)), data[:2], data[-2:]


def merge(a, b):
    """Reconstruct the summary of a concatenation from its two summaries."""
    left, front, tail = a
    right, head, back = b
    counts = [x + y for x, y in zip(left, right)]
    if b"|" in tail and b"\n" in head:
        bridge = tail + head
        for i, marker in enumerate(_MARKERS, 1):
            if marker in bridge:
                counts[i] += 1
                break
    return tuple(counts), (front + head)[:2], (tail + back)[-2:]


class _Board:
    __slots__ = ("_blocks", "_totals", "_last", "_reply")

    def __init__(self):
        self._blocks = []
        self._totals = list(_ZERO)
        self._last = b""
        self._reply = _ZERO, b"", b""

    def apply(self, data):
        if data == self._last:
            return self._reply

        blocks = self._blocks
        totals = self._totals
        n = len(data)
        needed = (n + _BLOCK - 1) // _BLOCK
        while len(blocks) > needed:
            _, removed = blocks.pop()
            for j, count in enumerate(removed):
                totals[j] -= count
        if needed > len(blocks):
            blocks.extend([(b"", _ZERO)] * (needed - len(blocks)))

        for i, start in enumerate(range(0, n, _BLOCK)):
            old, previous = blocks[i]
            # A former short final block can still be a prefix after an append.
            full = len(old) == _BLOCK + 2
            if (full or len(old) == n - start) and data.startswith(old, start):
                continue
            piece = data[start:start + _BLOCK + 2]
            current = _counts(piece, _BLOCK)
            blocks[i] = piece, current
            for j, value in enumerate(current):
                totals[j] += value - previous[j]
        self._last = data
        self._reply = tuple(totals), data[:2], data[-2:]
        return self._reply


def special():
    """Create a new board. Each apply consumes just the current snapshot."""
    return _Board()
