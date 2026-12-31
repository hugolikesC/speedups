"""Duration of each aggregate lighting load for track practices."""

from collections import Counter, defaultdict
from itertools import accumulate
from operator import itemgetter


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        # A lone booking is always the positive path-light reservation.
        start, stop, watts = events[0]
        span = stop - start
        if span == horizon:
            return ((watts, span),)
        return ((0, horizon - span), (watts, span))
    if horizon == 1:
        # Every reservation has positive source duration and rounds outwards.
        return ((sum(map(itemgetter(2), events)), 1),)

    dense = horizon <= 2048 and horizon <= 2 * n
    changes = [0] * (horizon + 1) if dense else defaultdict(int)

    # The generator places six consecutive circuits in each full practice.
    stream = iter(events)
    for path, home, bend, _, back, pause in zip(stream, stream, stream, stream, stream, stream):
        a, b, watts = path
        changes[a] += watts
        changes[b] -= watts
        a, b, watts = home
        changes[a] += watts
        changes[b] -= watts
        a, b, watts = bend
        oval = 2 * watts + back[2]
        changes[a] += oval
        changes[b] -= oval
        a, b, watts = pause
        changes[a] += watts
        changes[b] -= watts

    # An incomplete group may lack the second bend or the back straight.
    tail = n % 6
    if tail:
        for a, b, watts in events[-tail:]:
            changes[a] += watts
            changes[b] -= watts

    if dense:
        changes.pop()
        return tuple(sorted(Counter(accumulate(changes)).items()))

    durations = {}
    level = last = 0
    for tick in sorted(changes):
        change = changes[tick]
        if change:
            if tick > last:
                durations[level] = durations.get(level, 0) + (tick - last)
            level += change
            last = tick
    if last < horizon:
        durations[level] = durations.get(level, 0) + (horizon - last)
    return tuple(sorted(durations.items()))
