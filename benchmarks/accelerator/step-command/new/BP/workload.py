"""Retrieval counts and occupied bin-seconds for a parts carousel."""

from itertools import cycle, islice
from random import Random


def generate(seed, ticks):
    bits = Random(0 if seed is None else seed).getrandbits
    state = (1 + bits(3), 1 + bits(3), 1 + bits(3), 0, 0, 0)
    # A new pick list starts with ten extra seconds for the operator.
    stops = tuple(
        (1 + bits(3), (15 if i == 0 else 5) + bits(3))
        for i in range(4 + bits(2))
    )
    schedule = tuple(
        (
            (0, 1, 0, 0, 0, 0, 0),
            (0, 0, 1, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, arriving),
            (1, 0, 0, 1, 0, 0, 0),
            (seconds, seconds, seconds, 0, 1, 0, 0),
            (0, 0, 0, 0, 0, 1, seconds),
        )
        for arriving, seconds in stops
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    near, middle, far, retrieved, bin_seconds, elapsed = state
    for step in islice(cycle(schedule), ticks):
        seconds = step[5][6]
        bin_seconds += (near + middle + far) * seconds
        elapsed += seconds
        retrieved += near
        near, middle, far = middle, far, step[2][6]
    return near, middle, far, retrieved, bin_seconds, elapsed
