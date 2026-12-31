"""Signed power changes from soundstage lighting cues."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    rng = Random(seed)
    pick = rng.choice
    sizes = []
    remaining = n
    while remaining:
        size = rng.randint(16, 36)
        if remaining - size < 12:
            size = remaining
        sizes.append(size)
        remaining -= size

    # A stage can host successive setups. Another stage works in parallel
    # when the next slot would be shorter than half an hour.
    slots = min(len(sizes), max(1, horizon // 30))
    events = []
    add = events.append
    for index, size in enumerate(sizes):
        slot = index % slots
        left = horizon * slot // slots
        right = horizon * (slot + 1) // slots
        span = right - left
        call = left + span * rng.randint(3, 9) // 100
        wrap = right - span * rng.randint(4, 11) // 100
        focus = call + (wrap - call) * rng.randint(10, 20) // 100
        cut = wrap - (wrap - call) * rng.randint(5, 12) // 100

        # Work lights span the setup. The key and fill overlap through filming.
        add((call, wrap, pick((60, 80, 90, 120, 150))))
        if size == 1:
            continue
        key = pick((300, 450, 600, 900, 1200, 1800))
        add((focus, cut, key))
        if size == 2:
            continue
        ready = focus + (cut - focus) // 10
        add((ready, cut, pick((90, 150, 200, 300))))
        if size == 3:
            continue

        # Divide the remaining records among takes, retaining all n cues.
        takes = min(rng.randint(3, 7), size - 3, max(1, cut - ready))
        count, extra = divmod(size - 3, takes)
        for take in range(takes):
            mark = ready + (cut - ready) * take // takes
            end = ready + (cut - ready) * (take + 1) // takes
            a = mark + (end - mark) * rng.randint(5, 22) // 100
            b = end - (end - mark) * rng.randint(8, 25) // 100

            # One temporary key reduction or a booster, never two reductions
            # on the same bank at the same time.
            if rng.randrange(4):
                watts = -(key * pick((20, 30, 50, 70)) // 100)
            else:
                watts = pick((100, 200, 300, 600))
            add((a, b, watts))

            # Lamps sharing a cue can switch together. In-shot effects
            # may start later and finish before the end of the take.
            for _ in range(count + (take < extra) - 1):
                if rng.randrange(3):
                    add((a, b, pick((30, 60, 90, 120, 180, 300))))
                else:
                    start = a + (b - a) * rng.randrange(5) // 10
                    stop = b - (b - a) * rng.randrange(5) // 10
                    add((start, stop, pick((12, 25, 40, 75, 150))))
    return horizon, tuple(events)


def direct(horizon, events):
    """Dense minute-by-minute reference for short schedules."""
    changes = [0] * (horizon + 1)
    for a, b, watts in events:
        changes[a] += watts
        changes[b] -= watts
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
