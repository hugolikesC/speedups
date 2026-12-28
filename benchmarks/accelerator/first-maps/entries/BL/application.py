"""Place itinerary events in quarter-hour cells on an elapsed-time grid."""

from itertools import repeat
from operator import floordiv


_CELL_MS = 900_000
_FORTNIGHT_MS = 1_209_600_000


def label():
    return "Quarter-hour cells for itinerary events"


def unique(seed, n):
    # Sample a two-week planning window every two minutes, wrapping once.
    start = seed * (_CELL_MS + 1) % _FORTNIGHT_MS
    return tuple((start + i * 120_000) % _FORTNIGHT_MS for i in range(n))


def convert(item):
    return item // _CELL_MS


def fast(items):
    return tuple(map(floordiv, items, repeat(_CELL_MS)))
