"""Count shared telescope slots proposed by two observing teams.

Time is in five-minute ticks from the start of a booking period. The east
team lists possible starts forward from its first slot. The west team
works backward from its last slot. Each team has n nominal opportunities.
Their cadences, the east team's phase and the slots lost to early setup
vary by schedule. A shared start counts once, regardless of cadence.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Bound derived times. For long schedules a one-tick cadence makes
    # the far endpoint n itself. Setup removes at most a quarter of n.
    max_gap = min(9, max(1, 10_000_000 // max(1, n)))
    setup = min(6, n // 4)
    east_gap = rng.randint(1, max_gap)
    west_gap = rng.randint(1, max_gap)
    east_first = rng.randrange(east_gap) + rng.randint(0, setup) * east_gap
    west_stop = rng.randint(0, setup) * west_gap
    return east_first, n * east_gap, east_gap, n * west_gap, west_stop, -west_gap


def total(east_first, east_stop, east_step, west_first, west_stop, west_step):
    east = range(east_first, east_stop, east_step)
    west = range(west_first, west_stop, west_step)
    return sum(tick in west for tick in east)


def check(east_first, east_stop, east_step, west_first, west_stop, west_step):
    """Walk the west schedule and check the east team's phase directly."""
    matches = 0
    tick = west_first
    while tick > west_stop:
        if east_first <= tick < east_stop and (tick - east_first) % east_step == 0:
            matches += 1
        tick += west_step
    return matches
