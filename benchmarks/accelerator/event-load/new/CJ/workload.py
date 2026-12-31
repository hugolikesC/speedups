"""Equipment demand across independently scheduled photo studio bays."""

from collections import Counter
from itertools import accumulate
from random import Random


# Modeling lights in watts, flash recharge draw in watts, recharge seconds.
_KITS = ((60, 320, 1), (100, 480, 1), (160, 670, 2), (240, 920, 3))


def generate(seed, n, horizon):
    """Return exactly n device or adjustment records in shoot order."""
    rng = Random(seed)
    if horizon == 0:
        return 0, tuple((0, 0, rng.choice(_KITS)[0]) for _ in range(n))

    events = []
    add = events.append
    while len(events) < n:
        first = rng.randrange(horizon)
        light, power, recharge = rng.choice(_KITS)
        takes = rng.randint(2, 5)
        frames = rng.randint(2, 6)
        cadence = recharge + rng.randint(1, 4)
        active = (frames - 1) * cadence + recharge
        review = rng.randint(10, 35)
        stride = active + review
        stop = min(horizon, first + (takes - 1) * stride + active)

        # Log the steady devices first so each dimming adjustment has a base.
        add((first, stop, light))
        if len(events) == n:
            break
        boot = max(0, first - rng.randint(10, 45))
        export = min(horizon, stop + rng.randint(30, 120))
        add((boot, export, rng.choice((42, 65, 85, 110))))

        for take in range(takes):
            start = first + take * stride
            if start >= stop or len(events) == n:
                break
            for frame in range(frames):
                shot = start + frame * cadence
                if shot >= stop or len(events) == n:
                    break
                add((shot, min(stop, shot + recharge), power))
            dim = start + active
            if dim < stop and len(events) < n:
                add((dim, min(stop, dim + review), -(light // 2)))
    return horizon, tuple(events)


def direct(horizon, events):
    """Build the complete per-second histogram for a short capture."""
    delta = [0] * (horizon + 1)
    for a, b, watts in events:
        delta[a] += watts
        delta[b] -= watts
    delta.pop()
    return tuple(sorted(Counter(accumulate(delta)).items()))
