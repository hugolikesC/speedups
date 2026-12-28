"""Count occupied contacts for possible positions on an exhibition rail."""

from itertools import compress
from operator import itemgetter, mul
from random import Random


def label():
    return (
        "Check mounting pads against occupied slots on a display rail",
        "Place a long banner that touches the rail only at its end hooks",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Existing clips block groups of neighboring slots separated by gaps.
    width = 288 + pick(65)
    slots = [0] * width
    start = pick(12)
    while start < width:
        stop = min(width, start + 1 + pick(5))
        for i in range(start, stop):
            slots[i] = 1
        start = stop + 4 + pick(15)
    rail = tuple(slots)

    def placements(footprint):
        # A layout editor requests positions near the drop location first.
        count = width - len(footprint) + 1
        drop = pick(count)
        starts = tuple(sorted(range(count), key=lambda at: abs(at - drop)))
        return "cost", rail, footprint, starts

    pad = 2 + pick(2)
    pitch = 7 + pick(5)
    groups = 5 + pick(4)
    panel = tuple(int(i % pitch < pad) for i in range((groups - 1) * pitch + pad))
    banner_width = width // 2 + pick(width // 5)
    banner = (1,) + (0,) * (banner_width - 2) + (1,)
    return {"ordinary": placements(panel), "adverse": placements(banner)}


def _flags(values):
    try:
        data = bytes(values)
    except (ValueError, OverflowError):
        return None
    return data if data.count(0) + data.count(1) == len(data) else None


def special(payload):
    """Compute every requested score in order, including any repeats."""
    kind, rail, footprint, starts = payload
    if kind != "cost":
        raise ValueError("expected a translated dot product")
    m = len(footprint)
    if not starts:
        return ()
    if m == 0:
        return (0,) * len(starts)

    # For a shortlist, read only the requested windows. The scalar path
    # also handles signed weights or more contacts than one byte can count.
    if len(starts) > 2:
        flags = _flags(footprint)
        if flags is not None and flags.count(1) <= 255:
            occupied = _flags(rail)
            if occupied is not None:
                # Digit s of occupied >> (8*j) holds rail[s+j]. Summing
                # over active offsets cannot carry into the next byte.
                packed = int.from_bytes(occupied, "little")
                contacts = compress(range(m), flags)
                total = sum(packed >> (8 * offset) for offset in contacts)
                scores = total.to_bytes(len(rail), "little")
                return itemgetter(*starts)(scores)
    return tuple(sum(map(mul, rail[s:s + m], footprint)) for s in starts)
