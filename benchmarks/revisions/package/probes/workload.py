"""Count raised picks and distinct lifts in eight-shaft loom drafts."""

from random import Random


# Translate any byte to the position of one shaft (lowered or raised).
_BITS = tuple((bytes(1 << j) + b"\x01" * (1 << j)) * (128 >> j)
              for j in range(8))
_ZERO = (0,) * 8


def scan(data):
    if not data:
        return 0, None, None, _ZERO, _ZERO
    raised = []
    lifts = []
    for table in _BITS:
        flags = data.translate(table)
        raised.append(flags.count(1))
        lifts.append(flags[0] + flags.count(b"\x00\x01"))
    return len(data), data[0], data[-1], tuple(raised), tuple(lifts)


def merge(a, b):
    if not a[0]:
        return b
    if not b[0]:
        return a
    shared = a[2] & b[1]
    raised = tuple(x + y for x, y in zip(a[3], b[3]))
    lifts = tuple(a[4][j] + b[4][j] - ((shared >> j) & 1) for j in range(8))
    return a[0] + b[0], a[1], b[2], raised, lifts


def reference(data):
    # Directly tally masks and newly raised bits in chronological order.
    levels = [0] * 256
    starts = [0] * 256
    previous = 0
    for mask in data:
        levels[mask] += 1
        starts[mask & ~previous] += 1
        previous = mask

    def per_shaft(counts):
        return tuple(sum(counts[m] for m in range(256) if m & (1 << j))
                     for j in range(8))

    return (len(data), data[0] if data else None, data[-1] if data else None,
            per_shaft(levels), per_shaft(starts))


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def swatch(phase):
        # One alternating edge shaft. The other seven carry a diagonal
        # band whose width, direction, starting position and slope vary.
        band = (1 << (2 + pick(4))) - 1
        direction = 1 if pick(2) else -1
        offset = pick(7)
        hold = 1 + pick(3)
        repeat = bytearray()
        for j in range(14 * hold):
            shift = (offset + direction * (j // hold)) % 7
            bits = band << shift
            pattern = (bits | (bits >> 7)) & 127
            repeat.append((pattern << 1) | ((phase + j) & 1))
        return (bytes(repeat) * (1 + 256 // len(repeat)))[:256]

    control = b"\x55\xaa" * 128
    size = 21 + pick(5)
    documents = []
    for revision in range(56):
        if revision == 28:
            size += 3 + pick(3)
        parts = []
        for panel in range(4):
            if panel:
                parts.append(control)
            for _ in range(size - int(panel != 0)):
                parts.append(swatch(revision & 1))
        documents.append(b"".join(parts))
    return {"loom-lift-audit": (scan, merge, documents)}
