"""Synthetic net power at a shared cable-car meter."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not n:
        return horizon, ()

    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return state * bound >> 64

    trips, duties = divmod(n, 3)
    ready = [80 + draw(41), 130 + draw(71)]
    travel = (160 + draw(36), 205 + draw(46))
    opening = ready[0]
    closing = opening
    events = []
    for i in range(trips):
        line = int(ready[1] < ready[0])
        start = ready[line]
        stop = start + travel[line]
        closing = max(closing, stop)
        ready[line] = stop + 55 + draw(66)

        # Paired cabins travel in opposite directions. The passenger
        # imbalance tends to favor uphill traffic early and downhill late.
        bias = (16, 5, -3, -16)[4 * i // trips]
        difference = bias + draw(11) - draw(11)
        lifting = (3 + line) * difference
        friction = (27, 35)[line]
        cruise = friction + (lifting if lifting >= 0 else -((-lifting) * 3 // 4))
        ramp = 12 + draw(9)
        boost = 200 + draw(61)
        recovered = 3 * boost // 4
        events.append((start, start + ramp, cruise + boost))
        events.append((start + ramp, stop - ramp, cruise))
        events.append((stop - ramp, stop, cruise - recovered))

    # Any remaining records describe station service around opening and closing.
    if duties:
        events.append((15, opening + 15, 12 + draw(10)))
    if duties == 2:
        events.append((closing - 15, closing + 90, 5 + draw(5)))

    seconds = closing + 180
    for i, (a, b, kw) in enumerate(events):
        events[i] = (a * horizon // seconds, b * horizon // seconds, kw)
    return horizon, tuple(events)


def direct(horizon, events):
    changes = [0] * (horizon + 1)
    for a, b, kw in events:
        changes[a] += kw
        changes[b] -= kw
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
