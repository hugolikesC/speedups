"""First unfilled rental demand by depot and equipment class."""

from random import Random


def project(row):
    day, depot, item, owned, on_hire, workshop, requested = row
    if on_hire + workshop + requested > owned:
        return 100 * depot + item
    return 0


def special(rows, requests):
    """Build the first occurrence index in one pass over the supplied order."""
    first = {}
    first_filled = -1
    for i, (_, depot, item, owned, on_hire, workshop, requested) in enumerate(rows):
        if on_hire + workshop + requested > owned:
            first.setdefault(100 * depot + item, i)
        elif first_filled < 0:
            first_filled = i
    first[0] = first_filled
    return tuple(first.get(key, -1) for key in requests)


def _month(seed, regional):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # Each depot flags a priority class before the full catalog review.
    priority = tuple(100 * d + 1 + draw(12) for d in range(1, 5))
    catalog = tuple(100 * d + item for item in range(1, 14) for d in range(1, 5))
    fleet = [(d, item, 18 + draw(33), 12 + draw(19))
             for d in range(1, 5) for item in range(1, 13)]
    on_hire = [0] * len(fleet)
    rows = []
    for day in range(1, 29):
        weekend = 11 if (day - 1) % 7 >= 5 else 0
        for i, (d, item, owned, rate) in enumerate(fleet):
            busy = on_hire[i]
            workshop = min(owned - busy, draw(3))
            percent = rate + weekend + draw(13)
            # Draw the same potential event demand for both scenarios.
            surge = 85 + draw(66)
            if regional:
                event = day >= 22
            else:
                event = day >= 26 and d <= 2 and item <= 6
            if event:
                percent += surge
            requested = (owned * percent + 50) // 100
            rows.append((day, d, item, owned, busy, workshop, requested))
            # A two-day rental occupies its unit through the following day.
            on_hire[i] = min(requested, owned - busy - workshop)
    return tuple(rows), priority + catalog


def cases(seed):
    return {"ordinary": _month(seed, False), "adverse": _month(seed, True)}
