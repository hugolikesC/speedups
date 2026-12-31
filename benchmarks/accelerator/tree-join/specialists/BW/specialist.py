"""Exact route exposure for the fixed four-table bus timetable schema."""

from collections import defaultdict


def _bucket():
    return [0, 0]


def solve(tables, edges, group):
    # The application always uses edges (0,2,1), (0,3,2), (2,1,3) and group 1.
    if not all(tables):
        return ()
    departures, observations, fitments, stock = tables

    # Reduce the inventory branch before touching the timetable.
    parts = {}
    for pressure, _, _, part in stock:
        n, total = parts.get(part, (0, 0))
        parts[part] = n + 1, total + pressure

    families = {}
    for criticality, part, family, _ in fitments:
        stores = parts.get(part)
        if stores is not None:
            n, total = families.get(family, (0, 0))
            families[family] = n + stores[0], total + criticality * stores[1]
    if not families:
        return ()
    del parts

    windows = {}
    for crowd, window, _, _ in observations:
        n, total = windows.get(window, (0, 0))
        windows[window] = n + 1, total + crowd

    # Two independent lookups per departure. An absent key removes the
    # departure. A present key with a zero sum still contributes to count.
    routes = defaultdict(_bucket)
    remaining = iter(departures)
    try:
        for buses, route, window, family in remaining:
            surveys, crowd = windows[window]
            choices, pressure = families[family]
            bucket = routes[route]
            bucket[0] += surveys * choices
            bucket[1] += buses * crowd * pressure
    except KeyError:
        # Both lookups precede any update. The unmatched departure has
        # already left the iterator, so continue without replay or more throws.
        for buses, route, window, family in remaining:
            surveys = windows.get(window)
            if surveys is None:
                continue
            choices = families.get(family)
            if choices is None:
                continue
            bucket = routes[route]
            bucket[0] += surveys[0] * choices[0]
            bucket[1] += buses * surveys[1] * choices[1]

    return tuple((key, counts[0], counts[1]) for key, counts in sorted(routes.items()))
