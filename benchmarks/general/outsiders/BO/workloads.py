"""Find an internal opening in a print line's booking calendar."""

from bisect import bisect_left
from random import Random


_SLOTS = 144  # A twelve-hour shift in five-minute slots.
_SEPARATION = 5  # One existing booking plus four free slots.


def label():
    return (
        "Find a 20-minute print run between five-minute bookings as orders change",
        "Check successive full proposals for a lightly booked print shift",
    )


def _first(starts, occupied, pattern):
    if len(starts) < 2:
        return -1
    pos = occupied.find(pattern, starts[0] + 1, starts[-1])
    return -1 if pos < 0 else bisect_left(starts, pos) - 1


def special(payload):
    """The calendar contains unique increasing slot numbers from 0 through 143."""
    kind, separation, initial, edits = payload
    if kind != "jump":
        raise ValueError("expected a booking calendar")
    pattern = bytes(min(_SLOTS, max(0, separation - 1)))
    starts = list(initial)
    occupied = bytearray(_SLOTS)
    for slot in starts:
        occupied[slot] = 1
    out = [_first(starts, occupied, pattern)]
    for lo, hi, block in edits:
        if lo == 0 and hi == len(starts):
            occupied = bytearray(_SLOTS)
        else:
            for slot in starts[lo:hi]:
                occupied[slot] = 0
        for slot in block:
            occupied[slot] = 1
        starts[lo:hi] = block
        out.append(_first(starts, occupied, pattern))
    return tuple(out)


def _proposal(draw, minimum, spread, slack):
    # A group of consecutive short jobs, then some unbooked time.
    t = draw(4)
    starts = []
    while t < _SLOTS:
        stop = min(_SLOTS, t + minimum + draw(spread))
        starts.extend(range(t, stop))
        t = stop + draw(slack + 1)
    return tuple(starts)


def _adjustments(draw):
    initial = _proposal(draw, 6, 10, 5)
    starts = list(initial)
    edits = []
    for _ in range(32):
        action = draw(5)
        # An insertion point and the free interval immediately before it.
        gaps = []
        begin = 0
        for i, slot in enumerate(starts):
            if begin < slot:
                gaps.append((i, begin, slot))
            begin = slot + 1
        if begin < _SLOTS:
            gaps.append((len(starts), begin, _SLOTS))

        if starts and (action < 2 or not gaps):
            # Cancel up to four consecutive bookings from a single run.
            lo = draw(len(starts))
            hi = lo + 1
            limit = min(len(starts), hi + draw(4))
            while hi < limit and starts[hi] == starts[hi - 1] + 1:
                hi += 1
            block = ()
        else:
            i, begin, end = gaps[draw(len(gaps))]
            slot = begin + draw(end - begin)
            if starts and action == 2:
                # Retime a neighboring booking without crossing another one.
                lo = i - 1 if i and (i == len(starts) or draw(2)) else i
                hi = lo + 1
                block = (slot,)
            else:
                lo = hi = i
                block = tuple(range(slot, min(slot + 1 + draw(3), end)))
        starts[lo:hi] = block
        edits.append((lo, hi, block))
    return "jump", _SEPARATION, initial, tuple(edits)


def _proposals(draw):
    initial = _proposal(draw, 2, 5, 8)
    size = len(initial)
    edits = []
    for _ in range(24):
        replacement = _proposal(draw, 2, 5, 8)
        edits.append((0, size, replacement))
        size = len(replacement)
    return "jump", _SEPARATION, initial, tuple(edits)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(n * random())

    return {"ordinary": _adjustments(draw), "adverse": _proposals(draw)}
