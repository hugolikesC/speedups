"""Reports from cumulative packing-line counters sampled every 15 minutes."""

from itertools import pairwise
from random import Random


def label():
    return ("Show eight hours of packed and diverted counts every two hours",
            "Review short before and after panels for each line stoppage")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    n = 14 * 24 * 4
    packed, diverted = 10000 + pick(5000), 200 + pick(100)
    readings = [(packed, diverted)]
    stops = []
    idle = False
    for t in range(n):
        if t % 32 == 0:
            rate = 400 + pick(200)
        if pick(40) == 0:
            if not idle:
                stops.append(t)
            idle = True
        else:
            processed = rate + pick(81) - 40
            if idle:
                processed //= 2
            rejects = pick(9)
            packed += processed - rejects
            diverted += rejects
            idle = False
        readings.append((packed, diverted))

    data = tuple(readings)
    reports = tuple((end - 32, end) for end in range(32, n + 1, 8))
    panels = []
    for t in stops:
        # The first idle interval is the common reference in both panels.
        panels.append((max(0, t - 3), t + 1))
        panels.append((t, min(n, t + 4)))
    return {"ordinary": ("track", data, reports),
            "adverse": ("track", data, tuple(panels))}


def _changes(data, lo, hi):
    return tuple((x1 - x0, y1 - y0)
                 for (x0, y0), (x1, y1) in pairwise(data[lo:hi + 1]))


def special(payload):
    """Serve a batch of counter views using one dense span or direct slices."""
    kind, data, requests = payload
    if kind != "track":
        raise ValueError("Expected coordinate pairs")
    left, right, total = len(data), 0, 0
    for lo, hi in requests:
        if lo == hi:
            continue
        total += hi - lo
        if lo < left:
            left = lo
        if hi > right:
            right = hi
    if not total:
        return ((),) * len(requests)
    if total <= right - left:
        return tuple(_changes(data, lo, hi) for lo, hi in requests)
    changes = _changes(data, left, right)
    return tuple(changes[lo - left:hi - left] for lo, hi in requests)
