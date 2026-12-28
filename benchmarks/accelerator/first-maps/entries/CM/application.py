"""Group transit departures by the minute shown on a service-day board."""

from itertools import repeat
from operator import floordiv


def label():
    return "Transit departure board service minutes"


def unique(seed, n):
    # A 30-hour service window includes the following morning's night buses.
    window = 108_000
    start = (7919 * seed) % window
    # The window's only prime factors are 2, 3 and 5.
    stride = 30 * ((seed + seed // window) % 3600) + 1
    return tuple((start + i * stride) % window for i in range(n))


def convert(item):
    return item // 60


def fast(items):
    return tuple(map(floordiv, items, repeat(60)))
