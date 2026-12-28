"""Find the first completed delivery in a promised day, route and delay band."""

from random import Random


def project(row):
    scanned, _, due, route = row
    delay = scanned - due
    band = 2 if delay >= 60 else 1 if delay > 0 else 0
    return 1000 * (due // 1440) + 10 * route + band


def special(rows, requests):
    """Keep the earliest matching scan position for each report cell."""
    if not requests:
        return ()
    first = {}
    remember = first.setdefault
    if all(key % 10 == 2 for key in requests):
        # An hour-late report only needs to index the qualifying scans.
        for i, (scanned, _, due, route) in enumerate(rows):
            if scanned - due >= 60:
                remember(100 * (due // 1440) + route, i)
        return tuple(first.get(key // 10, -1) for key in requests)

    for i, row in enumerate(rows):
        remember(project(row), i)
    return tuple(first.get(key, -1) for key in requests)


def _week(seed, surge):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    start_day = 100 + draw(200)
    routes = range(11, 19)
    scans = []
    for day in range(start_day, start_day + 7):
        opening = day * 1440 + 9 * 60
        disrupted = 11 + draw(len(routes))
        extra = 18 if surge and day >= start_day + 5 else 0
        for route in routes:
            stops = 18 + draw(7) + extra
            last = opening
            for stop in range(1, stops + 1):
                due = opening + 480 * stop // stops
                planned = due - 22 + draw(31)
                scanned = max(planned, last + 15 + draw(4))
                if route == disrupted and stop == (stops + 1) // 2:
                    scanned += 85 + draw(31)
                scans.append((scanned, len(scans) + 1, due, route))
                last = scanned
    # Scan time orders the log. A parcel sequence number resolves ties.
    scans.sort()
    requests = tuple(1000 * day + 10 * route + 2
                     for day in range(start_day + 6, start_day - 1, -1)
                     for route in routes)
    return tuple(scans), requests


def cases(seed):
    return {"ordinary": _week(seed, False), "adverse": _week(seed, True)}
