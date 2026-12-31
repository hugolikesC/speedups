"""Power adjustments in a museum's automated exhibit lighting log."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    if any(type(v) is not int for v in (seed, n, horizon)):
        raise TypeError("integer seed, event count and duration required")
    if not 0 <= n <= 200000 or not 0 <= horizon <= 10**15:
        raise ValueError("unsupported event count or duration")

    rng = Random(seed)
    events = []
    while len(events) < n:
        cue = rng.randrange(max(1, horizon))
        scene = rng.randrange(10)
        if scene < 2:
            # A visitor approaches a case with a separate inspection light.
            watts = rng.choice((16, 24, 32, 48))
            events.append((cue, min(horizon, cue + rng.randint(20, 90)), watts))
        elif scene < 4:
            # Daylight temporarily replaces one bank of track lighting.
            saved = rng.randint(3, 12) * rng.choice((8, 10, 15))
            events.append((cue, min(horizon, cue + rng.randint(90, 600)), -saved))
        else:
            # The sampled cue marks one panel in a narrated diorama. Earlier
            # panels can have begun before the observation window opened.
            panels = rng.randint(2, 6)
            dwell = rng.randint(7, 20)
            overlap = rng.randrange(3)
            first = cue - rng.randrange(panels) * dwell
            start = max(0, first - 2)
            stop = min(horizon, first + panels * dwell + overlap + 3)
            bank = rng.choice((8, 10, 12)) * rng.randint(4, 9)
            events.append((start, stop, -bank))
            for panel in range(panels):
                on = first + panel * dwell
                if on >= horizon or len(events) == n:
                    break
                off = on + dwell + overlap
                if off > 0:
                    spots = rng.randint(1, 4) * rng.choice((8, 10, 12, 18))
                    events.append((max(0, on), min(horizon, off), spots))

    return horizon, tuple(events)


def direct(horizon, events):
    """Small windows only. Histogram the running wattage once per second."""
    changes = [0] * (horizon + 1)
    for start, stop, watts in events:
        changes[start] += watts
        changes[stop] -= watts
    changes.pop()
    levels = Counter(accumulate(changes))
    return tuple(sorted(levels.items()))
