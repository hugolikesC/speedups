"""Bike-share coverage on a fixed grid of service areas."""

from functools import reduce
from operator import or_
from random import Random


def label():
    return ("Bike-share coverage as bicycles move between stations",
            "One map comparison for a proposed corridor closure")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # A 1.6 km square district. Place one station near each 200 m block center.
    stations = tuple((x + pick(81) - 40, y + pick(81) - 40)
                     for y in range(100, 1600, 200) for x in range(100, 1600, 200))
    # A query point every 100 m. Each station occurs at most once per area.
    areas = tuple(bytes(i for i, (x, y) in enumerate(stations)
                        if abs(x - cx) + abs(y - cy) <= 550)
                  for cy in range(50, 1600, 100) for cx in range(50, 1600, 100))

    bikes = [pick(8) for _ in stations]
    closed = [pick(20) == 0 for _ in stations]

    def status(i):
        return min(4, bikes[i]), closed[i]

    initial = tuple(status(i) for i in range(len(stations)))
    updates = []
    for _ in range(24):
        reports = []
        for _ in range(1 + pick(3)):
            origin, destination = pick(len(stations)), pick(len(stations))
            if (origin == destination or closed[origin] or closed[destination]
                    or bikes[origin] == 0 or bikes[destination] == 8):
                continue
            bikes[origin] -= 1
            bikes[destination] += 1
            reports.append((origin, status(origin)))
            reports.append((destination, status(destination)))
        updates.append(tuple(reports))

    # A separate proposal starts from the same morning inventory.
    avenue = 1 + pick(6)
    closure = tuple((i, (initial[i][0], True)) for i in range(avenue, len(stations), 8))
    return {"ordinary": ("log", areas, initial, tuple(updates)),
            "adverse": ("log", areas, initial, (closure,))}


def special(payload):
    """Use one membership bit per station. Process reports in arrival order."""
    kind, areas, statuses, batches = payload
    if kind != "log":
        raise ValueError(kind)
    bits = tuple(1 << i for i in range(len(statuses)))
    bit = bits.__getitem__
    masks = []
    for area in areas:
        mask = reduce(or_, map(bit, area), 0)
        if mask.bit_count() != len(area):
            # A general event window may count the same ID more than once.
            masks = None
            break
        masks.append(mask)

    def snapshot(active):
        if masks is None:
            return bytes(sum((active >> i) & 1 for i in area) >= 8 for area in areas)
        return bytes((active & mask).bit_count() >= 8 for mask in masks)

    active = 0
    for i, (supply, closed) in enumerate(statuses):
        if supply >= 3 and not closed:
            active |= bits[i]

    out = [snapshot(active)]
    for reports in batches:
        previous = active
        for i, (supply, closed) in reports:
            if supply >= 3 and not closed:
                active |= bits[i]
            else:
                active &= ~bits[i]
        out.append(out[-1] if previous == active else snapshot(active))
    return tuple(out)
