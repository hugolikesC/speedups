"""Crew demand across a river ferry timetable."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not n:
        return horizon, ()
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * bound) >> 64

    days = (n + 143) // 144
    minutes = days * 1440
    events = []
    waves = (345, 900, 600, 375, 945)
    for day in range(days):
        quota = (day + 1) * n // days - len(events)
        tide = draw(25) - 12
        wave = draw(len(waves))
        roster = []
        while quota - len(roster) >= 3:
            remaining = quota - len(roster)
            legs = min(4 + draw(5), (remaining - 1) // 2)
            spare = remaining - (1 + 2 * legs)
            first = waves[wave] + tide + draw(51)
            wave = (wave + 1) % len(waves)
            crossing = 16 + draw(15)
            board = 6 + draw(5)
            unload = 4 + draw(4)
            spacing = crossing + unload + board
            last = first + (legs - 1) * spacing + crossing
            roster.append((first - board - 15, last + unload + 10, 2 + draw(3)))
            for leg in range(legs):
                depart = first + leg * spacing
                arrive = depart + crossing
                peak = 390 <= depart < 540 or 960 <= depart < 1110
                roster.append((depart - board, depart, 2 if peak else 1))
                roster.append((arrive, arrive + unload, 1))
                if spare and peak and draw(5) == 0:
                    # A group booking may be withdrawn after staff are requested.
                    extra = 1 + draw(2)
                    roster.append((depart - 15, depart, extra))
                    spare -= 1
                    if spare and draw(4) == 0:
                        roster.append((depart - 15, depart, -extra))
                        spare -= 1

        # The last one or two records cover relief at the commuter peaks.
        for peak in range(quota - len(roster)):
            start = (420, 990)[peak] + tide + draw(31)
            roster.append((start, start + 45 + draw(46), 1 + draw(2)))
        offset = day * 1440
        for a, b, crew in roster:
            start = (offset + a) * horizon // minutes
            stop = (offset + b) * horizon // minutes
            events.append((start, stop, crew))
    return horizon, tuple(events)


def direct(horizon, events):
    changes = [0] * (horizon + 1)
    for a, b, crew in events:
        changes[a] += crew
        changes[b] -= crew
    changes.pop()  # The terminal boundary is outside the reporting period.
    return tuple(sorted(Counter(accumulate(changes)).items()))
