"""Daily zucchini harvest records and reports from a growers' cooperative."""

from bisect import bisect_left
from itertools import accumulate, chain
from random import Random


def _harvest(rng, season, days, rain_percent):
    peak = rng.randrange(140, 901)
    rise = rng.randrange(9, 20)
    fall = rng.randrange(12, 25)
    rest = rng.randrange(7)
    carry = 0
    for day in range(days):
        rate = min(peak, peak * (day + 1) // rise, peak * (season - day) // fall)
        ready = carry + rate * rng.randrange(80, 121) // 100
        if day % 7 == rest or rng.randrange(100) < rain_percent:
            # Some unpicked fruit grows past market size before the next visit.
            carry = ready * 3 // 4
            yield 0
        else:
            carry = 0
            yield ready


def _plots(rng, n):
    rain_percent = rng.randrange(3, 13)
    remaining = n
    while remaining:
        season = rng.randrange(56, 99)
        days = min(season, remaining)
        yield tuple(_harvest(rng, season, days, rain_percent))
        remaining -= days


def _report(rng, boundaries):
    # Select a recorded day uniformly, then stay within its plot.
    end = rng.randrange(1, boundaries[-1] + 1)
    plot = bisect_left(boundaries, end)
    start = boundaries[plot - 1]
    kind = rng.randrange(10)
    if kind < 5:
        return max(start, end - 7), end
    if kind < 7:
        return max(start, end - 14), end
    if kind < 9:
        return start, end
    return start, boundaries[plot]


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("expected n >= 1 and q >= 0")
    rng = Random(seed)
    plots = tuple(_plots(rng, n))
    values = tuple(chain.from_iterable(plots))
    boundaries = tuple(accumulate(map(len, plots), initial=0))
    requests = tuple(_report(rng, boundaries) for _ in range(q))
    return values, requests
