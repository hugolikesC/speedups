"""Wagons awaiting transfer compared with the published freight timetable."""

from collections import Counter
from itertools import accumulate
from random import Random


def _slot(ready, spacing, phase):
    """First nominal collection at or after the specified minute."""
    return phase + ((ready - phase + spacing - 1) // spacing) * spacing


def generate(seed, n, horizon):
    if not n:
        return horizon, ()
    draw = Random(seed).randrange
    # Each route has its own timetable and one actual time per departure.
    routes = [(spacing, draw(spacing), {}) for spacing in (60, 90, 120, 180)]
    records = []
    arrival = 45
    last = 0
    while len(records) < n:
        arrival += draw(27, 70)
        if draw(14) == 0:
            arrival += draw(90, 240)
        delay = draw(-20, 21)
        if draw(10) == 0:
            delay += draw(40, 161)

        # Cuts on one inbound consist share its delay. Shunting order and
        # the receiving route determine which collection each cut can make.
        for order in range(min(draw(2, 8), n - len(records))):
            wagons = draw(3, 15)
            spacing, phase, calls = routes[draw(len(routes))]
            planned_ready = arrival + 25 + 6 * order + wagons
            planned = _slot(planned_ready, spacing, phase)
            ready = planned_ready + delay + draw(-5, 10)

            # A collection can be 9 minutes early or up to 18 late.
            # Only two consecutive slots can be candidates for the first
            # usable call because even the shortest spacing is 60 minutes.
            first = _slot(ready - 18, spacing, phase)
            for slot in (first, first + spacing):
                if slot not in calls:
                    calls[slot] = slot + draw(-9, 12) + draw(8)
                actual = calls[slot]
                if actual >= ready:
                    break

            if actual < planned:
                records.append((actual, planned, -wagons))
            else:
                records.append((planned, actual, wagons))
            last = max(last, planned, actual)

    # Sample at tick starts. A handoff between samples first affects the
    # next sample. The reporting window ends on a whole day boundary.
    minutes = ((last + 30 + 1439) // 1440) * 1440
    events = tuple(((a * horizon + minutes - 1) // minutes,
                    (b * horizon + minutes - 1) // minutes, weight)
                   for a, b, weight in records)
    return horizon, events


def direct(horizon, events):
    changes = [0] * (horizon + 1)
    for start, stop, wagons in events:
        changes[start] += wagons
        changes[stop] -= wagons
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
