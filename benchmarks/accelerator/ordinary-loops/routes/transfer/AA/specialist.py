"""Count shared rehearsal evenings by checking a single calendar period."""

from math import lcm


def total(choir_start, choir_stop, choir_gap, brass_start, brass_stop, brass_gap):
    start = max(choir_start, brass_start)
    stop = min(choir_stop, brass_stop)
    if start >= stop:
        return 0
    if choir_gap == brass_gap:
        # Equal gaps give identical or disjoint schedules in the overlap.
        if (choir_start - brass_start) % choir_gap:
            return 0
        return 1 + (stop - 1 - start) // choir_gap

    # Probe the less frequent series from its first date in the overlap.
    # Two shared dates must differ by a multiple of both gaps, so there
    # is at most one match per period. The supplied gaps need <= 4 probes.
    if choir_gap < brass_gap:
        choir_start, brass_start = brass_start, choir_start
        choir_gap, brass_gap = brass_gap, choir_gap
    period = lcm(choir_gap, brass_gap)
    first = start + (choir_start - start) % choir_gap
    for day in range(first, min(stop, start + period), choir_gap):
        if (day - brass_start) % brass_gap == 0:
            return 1 + (stop - 1 - day) // period
    return 0
