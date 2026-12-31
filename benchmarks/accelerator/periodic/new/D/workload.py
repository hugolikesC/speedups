"""Rotating ferry terminal crews with cumulative paid person-hours."""

from random import Random


def _day(early, late):
    night = 24 - early - late
    # Tomorrow's early crew rested today. Each outgoing watch includes
    # one extra person-hour for its lead to brief the next watch.
    return (
        (0, 0, 0, 1, 0, 0, 0, 0, 0),
        (1, 0, 0, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 0, 0, 0, 0, 0, 0),
        (0, 0, 1, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 0, 0, 0, 0, 1, 0),
        (early, 0, 0, 0, 1, 0, 0, 0, 1),
        (0, late, 0, 0, 0, 1, 0, 0, 1),
        (0, 0, night, 0, 0, 0, 1, 0, 1),
    )


def generate(seed, ticks):
    draw = Random(seed).getrandbits
    crews = (6 + draw(1), 4 + draw(2), 4 + draw(1), 5 + draw(2))
    hours = tuple(size * (30 + draw(4)) + draw(3) for size in crews)
    # Friday and Saturday have longer daytime sailing windows.
    week = tuple(_day(base + draw(1), base + draw(1))
                 for base in (7, 7, 7, 7, 8, 8, 7))
    return crews + hours, week, ticks


def direct(state, schedule, ticks):
    if not ticks:
        return state
    early, late, night, rest, he, hl, hn, hr = state
    watches = tuple((s[5][0], s[6][1], s[7][2]) for s in schedule)
    for day in range(ticks):
        a, b, c = watches[day % 7]
        he, hl, hn, hr = hr, he + early*a + 1, hl + late*b + 1, hn + night*c + 1
        early, late, night, rest = rest, early, late, night
    return early, late, night, rest, he, hl, hn, hr
