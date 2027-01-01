"""Seconds of simultaneous demand on the same parts feeder.

Two kitting lines start at feeder zero and visit all feeders in the same
cyclic order. Each draws parts for a fixed number of seconds per feeder.
Count whole seconds of shared demand in the first n seconds of the plan,
before any delays from contention. Both lines switch at the start of a
second when due. Equal dwell times give n, and an empty shift gives zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # The lines share a controller tick but can hold for different tick counts.
    tick = rng.randint(1, 5)
    east = tick * rng.randint(1, 40)
    west = tick * rng.randint(1, 40)
    feeders = rng.randint(2, 48)
    return n, east, west, feeders


def total(n, east, west, feeders):
    return sum((i // east) % feeders == (i // west) % feeders for i in range(n))


def check(n, east, west, feeders):
    # After this many seconds each line has made a whole number of tours.
    period = east * west * feeders
    repeats, tail = divmod(n, period)
    stop = period if repeats else tail

    # Sweep the change times. Each interval counts once per complete period
    # and its intersection with the remaining prefix counts once more.
    east_bin = west_bin = start = shared = 0
    east_change = east
    west_change = west
    while start < stop:
        end = min(east_change, west_change, stop)
        if east_bin == west_bin:
            shared += repeats * (end - start)
            if start < tail:
                shared += min(end, tail) - start
        if end == east_change:
            east_bin = (east_bin + 1) % feeders
            east_change += east
        if end == west_change:
            west_bin = (west_bin + 1) % feeders
            west_change += west
        start = end
    return shared
