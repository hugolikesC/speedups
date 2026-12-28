"""Shelf replenishment from complete stock and target snapshots."""

from random import Random


_EMPTY = (0, -1, -1, 0, 0, 0, 0)
_PAGE = 1024


def _shortages(stock, target, guard, width):
    # Each 16-bit lane holds 256 + target - stock in [1, 511].
    delta = (target | guard) - stock
    flags = delta & guard
    # A set ninth bit selects the low eight bits. Negative gaps become zero.
    gaps = delta & (flags - (flags >> 8))
    units = gaps.to_bytes(width, "little")[::2]
    return len(units) - units.count(0), sum(units)


def _pairs(data):
    lanes = (len(data) + 1) // 2
    guard = int.from_bytes(b"\x00\x01" * lanes, "little")
    mask = guard - (guard >> 8)
    raw = int.from_bytes(data, "little")
    even = raw & mask
    odd = (raw >> 8) & mask
    # A missing right byte reads as a zero target, contributing no shortage.
    return (_shortages(even, odd, guard, 2 * lanes)
            + _shortages(odd, even >> 16, guard, 2 * lanes))


def scan(data):
    """Parity, endpoints and (short location count, units due) for both phases."""
    if not data:
        return _EMPTY
    return (len(data) & 1, data[0], data[-1]) + _pairs(data)


def merge(a, b):
    if a[1] == -1:
        return b
    if b[1] == -1:
        return a
    p, first, last, count0, units0, count1, units1 = a
    q, head, tail, n0, u0, n1, u1 = b
    # Relative to the right piece the crossing pair starts at -1, an odd index.
    if head > last:
        n1 += 1
        u1 += head - last
    if p:
        n0, u0, n1, u1 = n1, u1, n0, u0
    return p ^ q, first, tail, count0 + n0, units0 + u0, count1 + n1, units1 + u1


class _ShelfPoll:
    __slots__ = ("previous", "pages", "answer")

    def __init__(self):
        self.previous = b""
        self.pages = ()
        self.answer = _EMPTY

    def apply(self, data):
        if data == self.previous:
            return self.answer
        pages = []
        if data:
            same_size = len(data) == len(self.previous)
            old = memoryview(self.previous)
            for start in range(0, len(data), _PAGE):
                # Own pairs by their starting position. Include the next byte
                # to account for the pair crossing the right page boundary.
                end = start + _PAGE + 1
                if same_size and data.startswith(old[start:end], start):
                    pages.append(self.pages[start // _PAGE])
                else:
                    pages.append(_pairs(data[start:end]))
            answer = (len(data) & 1, data[0], data[-1], *map(sum, zip(*pages)))
        else:
            answer = _EMPTY
        self.previous = data
        self.pages = pages
        self.answer = answer
        return answer


def special():
    return _ShelfPoll()


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    locations = 8000
    targets = (4, 6, 8, 12, 16, 24, 36, 48)
    shelves = bytearray()
    for _ in range(locations):
        target = targets[pick(len(targets))]
        stock = target if pick(4) else pick(target)
        shelves.extend((stock, target))

    snapshots = []
    for poll in range(48):
        # The store publishes changes every 20 seconds. The display polls every 5.
        if poll and poll % 4 == 0:
            for _ in range(1 + pick(5)):
                i = 2 * pick(locations)
                shelves[i] = max(0, shelves[i] - 1 - pick(3))
            if pick(3) == 0:
                start = 2 * pick(locations - 11)
                shelves[start:start + 24:2] = shelves[start + 1:start + 24:2]
        snapshots.append(bytes(shelves))
    return {"Shelf replenishment polls": tuple(snapshots)}
