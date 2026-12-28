"""Allocate equal worker slots between interactive previews and queued exports."""

from array import array
from itertools import accumulate
from random import Random


_CHUNK = 4096


def label():
    return ("Share render slots as an editor moves between editing, review and idle",
            "Rebalance render slots from the active queue counts on every tick")


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def percent(lo, hi):
        return (256 * (lo + draw(hi - lo + 1)) + 50) // 100

    # The requested export share follows editor activity. Limit how abruptly
    # preview capacity can change when a new activity begins.
    targets = (percent(8, 20), percent(25, 45), percent(65, 90))
    mode = draw(3)
    share = targets[mode]
    policy = bytearray()
    length = 3200 + draw(801)
    while len(policy) < length:
        duration = (60, 100, 180)[mode] + draw(220)
        for _ in range(min(duration, length - len(policy))):
            share += max(-3, min(3, targets[mode] - share))
            policy.append(share)
        mode = (mode + 1 + draw(2)) % 3

    # An alternative controller receives fresh counts of backlogged queues.
    # Each queue has an equal claim, regardless of which class it belongs to.
    previews, exports = 1 + draw(64), 1 + draw(64)
    demand = bytearray()
    for _ in range(3200 + draw(801)):
        previews = min(64, max(1, previews + draw(7) - 3))
        exports = min(64, max(1, exports + draw(7) - 3))
        demand.append((256 * exports) // (previews + exports))

    return {"ordinary": ("raster", draw(256), bytes(policy)),
            "adverse": ("raster", draw(256), bytes(demand))}


def special(payload):
    kind, credit, shares = payload
    if kind != "raster":
        raise ValueError("expected a fractional allocation stream")

    # Locate the byte containing bit 8 on this machine. Each chunk total
    # fits in an unsigned long, including the incoming credit.
    offset = array("L", (256,)).tobytes().index(1)
    pieces = []
    grants = 0
    for start in range(0, len(shares), _CHUNK):
        block = shares[start:start + _CHUNK]
        sums = array("L", accumulate(block, initial=credit))
        high = sums.tobytes()[offset::sums.itemsize]
        word = int.from_bytes(high, "little")
        # The grant count increases by zero or one. A change in its parity
        # gives exactly the dispatch decision for the corresponding slot.
        changes = word ^ (word >> 8)
        flags = changes & int.from_bytes(b"\x01" * len(block), "little")
        pieces.append(flags.to_bytes(len(block), "little"))
        grants += sums[-1] >> 8
        credit = sums[-1] & 255

    return credit, grants, b"".join(pieces)
