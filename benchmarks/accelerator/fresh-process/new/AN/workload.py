"""Pickup timing reports for a takeaway pizza kitchen."""

from heapq import heapreplace
from random import Random


def _evening(rng, values, limit, slots, quote):
    """Append tickets in arrival order and record quarter-hour boundaries."""
    available = [0] * slots
    cuts = [len(values)]
    rush_end = 4 + rng.randrange(3, 8)
    peak = rng.randrange(9, 16)
    for quarter in range(rush_end + 5):
        if quarter < 4:
            count = rng.randrange(1, 7)
        elif quarter < rush_end:
            count = peak + rng.randrange(-3, 4)
        else:
            count = rng.randrange(6)

        for second in sorted(rng.randrange(900) for _ in range(count)):
            arrival = quarter * 900 + second
            bake = rng.randrange(360, 601)
            if rng.randrange(32) == 0:
                bake *= 2  # A remake occupies the same oven slot.
            ready = max(arrival, available[0]) + bake
            heapreplace(available, ready)
            values.append(ready - arrival - quote)
            if len(values) == limit:
                break

        cuts.append(len(values))
        if len(values) == limit:
            break

    # The last evening may end before the rush even starts.
    stop = len(cuts) - 1
    rush = cuts[min(4, stop)], cuts[min(rush_end, stop)]
    return tuple(cuts), rush


def _report(rng, evenings):
    day = rng.randrange(len(evenings))
    cuts, rush = evenings[day]
    kind = rng.randrange(10)
    if kind == 0:
        first, _ = evenings[max(0, day - 6)]
        return first[0], cuts[-1]
    if kind <= 2:
        return cuts[0], cuts[-1]
    if kind <= 4:
        return rush

    quarters = len(cuts) - 1
    width = min(quarters, rng.choice((1, 2, 4)))
    start = rng.randrange(quarters - width + 1)
    return cuts[start], cuts[start + width]


def generate(seed, n, q):
    """Return signed seconds past the pickup quote and ticket ranges."""
    if type(n) is not int or type(q) is not int:
        raise TypeError("n and q must be integers")
    if n < 1 or q < 0:
        raise ValueError("expected n >= 1 and q >= 0")

    rng = Random(seed)
    slots = rng.randrange(4, 7)
    quote = 60 * rng.randrange(10, 15)
    values = []
    evenings = []
    while len(values) < n:
        evenings.append(_evening(rng, values, n, slots, quote))
    requests = tuple(_report(rng, evenings) for _ in range(q))
    return tuple(values), requests
