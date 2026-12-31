"""Water demand across a cooperative's overnight orchard rotations."""

from collections import Counter
from itertools import accumulate
from random import Random


_WINDOW = 4 * 60 * 60
_NIGHT = 3 * _WINDOW


def _tick(second, horizon):
    """First sample at or after a boundary on the controller clock."""
    return (second * horizon + _NIGHT - 1) // _NIGHT


def generate(seed, n, horizon):
    """Return n scheduled valve records in controller order, in litres per minute."""
    if seed is None:
        seed = 0
    rng = Random(2 * seed if seed >= 0 else -2 * seed - 1)
    events = []
    while len(events) < n:
        # Independent manifolds share one of three four-hour release windows.
        start = rng.randrange(3) * _WINDOW
        if rng.randrange(3) == 0:
            start += rng.randint(1, 1200)
        changeover = rng.choice((0, 0, 30, 60))
        passes = rng.randint(2, 4)
        per_row = rng.choice((4, 5, 6, 8))
        rows = rng.sample(range(5, 19), rng.randint(2, 4))
        blocks = [(r * per_row, rng.randint(8, 12)) for r in rows]

        # A block soaks while its neighbours receive their pulses.
        for turn in range(passes):
            for flow, minutes in blocks:
                stop = start + 60 * minutes
                end = _tick(stop, horizon)
                events.append((_tick(start, horizon), end, flow))
                if turn == passes - 1 and rng.randrange(4) == 0:
                    # The moisture target was met during the final pulse.
                    # Cancel just the undelivered tail of the planned flow.
                    cutoff = stop - 60 * rng.randint(1, minutes // 2)
                    events.append((_tick(cutoff, horizon), end, -flow))
                start = stop + changeover

    # The reporting cutoff can fall partway through a controller's log.
    del events[n:]
    return horizon, tuple(events)


def direct(horizon, events):
    """Dense reference for short reporting grids only."""
    changes = [0] * (horizon + 1)
    for start, end, flow in events:
        changes[start] += flow
        changes[end] -= flow
    changes.pop()  # the boundary after the final tick has no duration
    return tuple(sorted(Counter(accumulate(changes)).items()))
