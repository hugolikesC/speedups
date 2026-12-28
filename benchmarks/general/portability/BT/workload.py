"""Locate each order's next scheduled operation for a complete status page."""

from itertools import repeat
from operator import itemgetter
from random import Random


def project(row):
    return row[1]


def special(rows, requests):
    # Later assignments in this reverse traversal keep the earliest slot.
    positions = range(len(rows) - 1, -1, -1)
    first = dict(zip(map(itemgetter(1), reversed(rows)), positions))
    return tuple(map(first.get, requests, repeat(-1)))


def _snapshot(draw, rush_page):
    def pick(n):
        return int(draw() * n)

    # The order register includes headers awaiting material release.
    base = 100000 + pick(800000)
    headers = tuple(range(base, base + 288))
    priority = sorted(headers, key=lambda _: draw())
    rush = priority[:16]
    # One rush order and 32 regular orders are still on hold.
    released = [(0, order, 0) for order in rush[1:]]
    regular = [(480 + pick(2400), order, pick(4)) for order in priority[48:]]
    released.extend(sorted(regular))

    # Each station has one queue. Route in order, allowing five minutes
    # between stations. Start times use production minutes from shift start.
    seconds = (12, 25, 16, 10, 8)
    free = [0] * len(seconds)
    rows = []
    for ready, order, first in released:
        units = 10 + pick(80)
        for stage in range(first, len(seconds)):
            start = max(ready, free[stage])
            duration = 5 + (units * seconds[stage] + 59) // 60
            rows.append((start, order, stage + 1, units, duration))
            free[stage] = start + duration
            ready = free[stage] + 5
    rows.sort()

    if rush_page:
        page = tuple(rush)
    else:
        # The planner opens the whole register page around a held order.
        offset = (priority[16] - base) // 48 * 48
        page = headers[offset:offset + 48]
    return tuple(rows), page


def cases(seed):
    draw = Random(seed).random
    return {"ordinary": _snapshot(draw, False), "adverse": _snapshot(draw, True)}
