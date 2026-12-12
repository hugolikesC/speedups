"""Synthetic stop departure boards and a regional transit route directory."""

from itertools import permutations
from random import Random
from types import MappingProxyType


def _timetable():
    stops = [[] for _ in range(12 * 18)]

    def add_line(path, line, directions, gap, travel):
        # First and last permitted times at each stop, in minutes.
        # A vehicle at its final stop no longer boards passengers.
        for stations, suffix, start in ((path, directions[0], 300),
                                        (path[::-1], directions[1], 305)):
            for i, stop in enumerate(stations[:-1]):
                offset = i * travel
                stops[stop].append((line + suffix, start + offset, 1380 + offset, gap))

    for row in range(12):
        add_line(range(18 * row, 18 * (row + 1)), f"H{row + 1:02}", "EW",
                 (10, 12, 15)[row % 3], 2)
    for i, col in enumerate(range(1, 18, 3)):
        add_line(range(col, 12 * 18, 18), f"V{i + 1:02}", "SN", (12, 20)[i % 2], 3)
    return tuple(map(tuple, stops))


def _boards(seed):
    services = _timetable()

    def board(key):
        stop, minute = map(int, key.split("@"))
        departures = []
        for line, first, last, gap in services[stop]:
            step = max(0, (minute - first + gap - 1) // gap)
            start = first + step * gap
            for t in range(start, min(last + 1, start + 3 * gap), gap):
                departures.append((t, line))
        if not departures:
            return None
        departures.sort()
        return " | ".join(f"{t // 60:02}:{t % 60:02} {line}"
                          for t, line in departures[:3])

    rng = Random(seed)
    views = []
    for minute in (305, 487, 723, 1042, 1405):
        top, left = rng.randrange(9), rng.randrange(14)
        for view in range(10):
            if view:
                moves = [(top - 1, left), (top, left + 1), (top + 1, left), (top, left - 1)]
                valid = [(r, c) for r, c in moves if 0 <= r <= 8 and 0 <= c <= 13]
                top, left = rng.choice(valid)
            views.append([f"{r * 18 + c}@{minute}"
                          for r in range(top, top + 4) for c in range(left, left + 5)])
    return "d-stop-boards", board, views


def _directory(seed):
    rng = Random(seed)
    landmarks = ("Arcade", "Bridge", "Campus", "Depot", "Gardens",
                 "Market", "Museum", "Pier", "Square")
    links = tuple(permutations(landmarks, 2))
    records, pages = {}, []
    for district in range(1, 13):
        active = sorted(rng.sample(range(1, len(links) + 1), rng.randint(45, 63)))
        for number in active:
            records[f"R{district:02}-{number:02}"] = links[number - 1]
        ids = [f"R{district:02}-{n:02}" for n in active]
        pages.extend(ids[i:i + 20] for i in range(0, len(ids), 20))

    routes = MappingProxyType(records)

    def label(key):
        origin, destination = routes[key]
        return f"{key} {origin} to {destination}"

    return "d-route-directory", label, pages


def cases(seed):
    """Yield two independent, fully materialized streams in a fixed order."""
    yield _boards(seed)
    yield _directory(seed + 1)
