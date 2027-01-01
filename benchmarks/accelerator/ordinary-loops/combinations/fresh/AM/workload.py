"""Count the sachets filled by a packing machine over n production runs.

Each active station fills the same number of sachets per minute. The
first run uses the starting rate, station count and duration in minutes.
Between runs all three increase by fixed amounts. This planning model
assumes no downtime or capacity limit. Zero runs produce no sachets.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    rate = rng.randint(12, 48)
    stations = rng.randint(1, 6)
    minutes = rng.randint(5, 30)
    rate_gain = rng.randint(1, 5)
    added_stations = rng.randint(1, 2)
    extra_minutes = rng.randint(1, 6)
    return n, rate, stations, minutes, rate_gain, added_stations, extra_minutes


def total(n, rate, stations, minutes, rate_gain, added_stations, extra_minutes):
    sachets = 0
    for _ in range(n):
        sachets += rate * stations * minutes
        rate += rate_gain
        stations += added_stations
        minutes += extra_minutes
    return sachets


def check(n, rate, stations, minutes, rate_gain, added_stations, extra_minutes):
    """Derive each run's settings directly from its zero-based index."""
    return sum(
        (rate + run * rate_gain)
        * (stations + run * added_stations)
        * (minutes + run * extra_minutes)
        for run in range(n)
    )
