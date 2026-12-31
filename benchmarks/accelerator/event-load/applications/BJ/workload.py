"""Net battery draw across a production equipment pool."""

from collections import Counter
from itertools import accumulate
from random import Random


# Draw watts, fast charge watts, shortest and longest use in minutes.
_EQUIPMENT = (
    (36, 60, 65, 145),   # camera
    (18, 30, 75, 160),   # field monitor
    (72, 96, 40, 110),   # LED panel
    (12, 24, 100, 180),  # wireless link
)


def generate(seed, n, horizon):
    """Return n power intervals over a twelve-hour shift at the given resolution."""
    rng = Random(seed)
    events = []
    while len(events) < n:
        watts, rate, shortest, longest = rng.choice(_EQUIPMENT)
        duration = rng.randint(max(1, shortest * horizon // 720),
                               max(1, longest * horizon // 720))
        if horizon and rng.randrange(8) == 0:
            # A night crew hands back a depleted pack near opening.
            dock = rng.randrange(1 + horizon // 48)
        else:
            # Four crew calls, with equipment issued over the next half hour.
            call = rng.randrange(4)
            start = call * horizon // 4 + rng.randrange(1 + horizon // 24)
            end = min(horizon, start + duration)
            events.append((start, end, watts))
            if len(events) == n or end == horizon:
                continue
            dock = end + rng.randrange(1 + horizon // 40)
            if dock >= horizon:
                continue

        # Restore about four fifths at full power. Round both stages down
        # to avoid crediting more energy than this pack previously used.
        energy = watts * duration
        fast = (4 * energy) // (5 * rate)
        slow = (energy - fast * rate) // (rate // 2)
        switch = min(horizon, dock + fast)
        if dock < switch:
            events.append((dock, switch, -rate))
        if len(events) < n and slow and switch < horizon:
            events.append((switch, min(horizon, switch + slow), -(rate // 2)))
    return horizon, tuple(events)


def direct(horizon, events):
    """Dense reference for small tick counts only."""
    changes = [0] * (horizon + 1)
    for start, end, watts in events:
        changes[start] += watts
        changes[end] -= watts
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
