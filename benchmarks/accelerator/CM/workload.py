"""Estimate individual shelving and reservation tasks for a city library."""

from operator import itemgetter
from random import Random


# Standard handling seconds at the two desks and extra reach time by level.
_DESK = (10, 20)
_REACH = (8, 4, 2, 0, 0, 2, 5, 9)
_BLOCK = 15


def label():
    return "Library shelving and reservation work units"


def score(item):
    """Round-trip walking and handling seconds for one shelf ticket."""
    mode = item >> 13
    aisle = (item >> 9) & 15
    bay = (item >> 4) & 31
    level = item & 7
    across = 15 - aisle if mode else aisle
    return _DESK[mode] + 4 * across + 2 * (bay + 1) + _REACH[level]


def post(value):
    """Charge a whole work unit for any part of a fifteen-second block."""
    return (value + _BLOCK - 1) // _BLOCK


def _ordinary(draw):
    # Four zones of four aisles each. Consecutive volumes in one delivery
    # can occupy the same shelf and still need separate handling estimates.
    def append(queue, zone, count):
        for _ in range(count):
            if queue and draw(6) == 0:
                queue.append(queue[-1])
            else:
                mode = 1 if draw(4) == 0 else 0
                queue.append(mode * 8192 + zone * 2048 + draw(2048))

    queues = [[], [], [], []]
    frames = []
    for visit in range(9):
        order = [0, 1, 2, 3]
        for i in range(3, 0, -1):
            j = draw(i + 1)
            order[i], order[j] = order[j], order[i]
        for zone in order:
            queue = queues[zone]
            if visit:
                done = 5 + draw(10)
                del queue[:done]
                append(queue, zone, done + draw(7) - 3)
            else:
                append(queue, zone, 96 + draw(49))
            frames.append(((), tuple(queue)))
    return (), tuple(frames)


def _adverse(draw):
    # At the central desk each fresh cart or reservation list is seen
    # once. Its tickets can point anywhere in the building.
    frames = []
    for _ in range(36):
        mode = draw(2)
        count = 96 + draw(97)
        items = tuple(mode * 8192 + draw(8192) for _ in range(count))
        frames.append(((), items))
    return (), tuple(frames)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    return {"ordinary": _ordinary(draw), "adverse": _adverse(draw)}


def special(payload):
    """Build one shared strip of work units and gather each frame in order."""
    _, frames = payload

    # Base seconds before reaching for a book in bay zero. A bay adds two
    # seconds, so all 32 aisle/desk combinations take slices of one strip.
    starts = [desk + 4 * distance + 2
              for desk, distances in ((_DESK[0], range(16)), (_DESK[1], range(15, -1, -1)))
              for distance in distances]
    first = min(starts)
    last = max(starts) + 2 * 31

    # Index by seconds. Positions 1..15 give one unit, 16..30 give two, etc.
    units = b"\x00" + b"".join(bytes((unit,)) * _BLOCK
                               for unit in range(1, post(last + max(_REACH)) + 1))
    strip = bytearray(((last - first) // 2 + 1) * 16)
    for level, extra in enumerate(_REACH):
        column = units[first + extra:last + extra + 1:2]
        strip[level::16] = column
        strip[level + 8::16] = column  # Both sides have the same walking cost.

    offsets = ((start - first) // 2 * 16 for start in starts)
    lookup = b"".join(strip[i:i + 512] for i in offsets)
    # At least eight entries per frame, so itemgetter always returns a tuple.
    return tuple(itemgetter(*items)(lookup) for _, items in frames)
