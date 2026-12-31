"""Minutes at each combined flow rate for independently timed sprinkler zones."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    """Return the report length and n valve openings in controller order."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    def flow():
        heads = 2 + draw(7)
        per_head = 2 + draw(4)
        return heads * per_head

    if horizon == 0:
        return 0, tuple((0, 0, flow()) for _ in range(n))

    openings = []
    while len(openings) < n:
        # Day boundaries are at 5 am. Prefer morning starts, with a
        # second window from 6 pm. Most timers use five-minute settings.
        window = 1440 * (draw(horizon) // 1440)
        if window + 780 < horizon and draw(4) == 0:
            window += 780
        available = min(120, horizon - window)
        offset = draw(available)
        if available >= 5 and draw(4):
            offset -= offset % 5
        first = window + offset

        zones = tuple((4 + draw(9), flow()) for _ in range(2 + draw(5)))
        interval = 1440 * (1 + draw(3))
        passes = 1 + draw(2)
        soak = 10 + 5 * draw(3)
        for visit in range(1 + draw(4)):
            start = first + interval * visit
            if start >= horizon:
                break
            for _ in range(passes):
                for minutes, rate in zones:
                    if start >= horizon:
                        break
                    stop = min(horizon, start + minutes)
                    openings.append((start, stop, rate))
                    if len(openings) == n:
                        return horizon, tuple(openings)
                    start = stop
                start += soak
    return horizon, tuple(openings)


def direct(horizon, events):
    """Compute the minute-by-minute flow histogram for short windows."""
    changes = [0] * (horizon + 1)
    for start, stop, rate in events:
        changes[start] += rate
        changes[stop] -= rate
    changes.pop()
    minutes = Counter(accumulate(changes))
    return tuple(sorted(minutes.items()))
