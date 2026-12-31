"""Daily rail connections between arriving and departing passenger cars."""

from collections import Counter
from math import isqrt
from random import Random

PEAK = (7, 8, 9, 16, 17, 18)
LENGTHS = ((2, 3, 4), (4, 6, 8), (5, 6, 7, 8))
CALLS = ((1, 1, 2), (1, 2, 2), (2, 3, 3))


def _fleet(rng, n):
    # Local, commuter and intercity trains use distinct formation families.
    kinds = [1, 2, 3]
    rng.shuffle(kinds)
    fleet = []
    cars = []
    for layout in range(max(1, min(isqrt(n), n // 8))):
        kind = kinds[layout % len(kinds)]
        fleet.append(kind)
        length = min(n, rng.choice(LENGTHS[kind - 1]))
        baggage = kind == 3 and length >= 5 and rng.randrange(3) == 0
        for position in range(1, length + 1):
            doors = 2 if kind == 2 else 1
            if baggage and position == length:
                doors = 0
            cars.append((doors, layout, position, kind))
    return tuple(fleet), tuple(cars)


def generate(seed, n):
    """Build n inbound calls, their connection options and service grouping."""
    if not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 transfer calls")

    rng = Random(seed)
    fleet, cars = _fleet(rng, n)
    stations = max(3, isqrt(n))
    runs = []
    calls = []
    while len(calls) < n:
        layout = rng.randrange(len(fleet))
        kind = fleet[layout]
        run = len(runs)
        runs.append((1, run, kind, layout))

        hour = rng.choice(PEAK) if kind == 2 and rng.randrange(2) else rng.randrange(6, 21)
        station = rng.randrange(stations)
        direction = rng.choice((-1, 1))
        length = min(n - len(calls), rng.choice(CALLS[kind - 1]))
        for step in range(length):
            stop = (station + direction * step) % stations
            pulse = 24 * stop + hour + step
            arrival = 60 * (hour + step) - rng.randrange(3, 11)
            calls.append((1, pulse, arrival, run))

    # Trains leave shortly after the hour. Onward service ends before 10 pm.
    demand = Counter(row[1] for row in calls)
    departures = []
    for pulse in sorted(demand):
        hour = pulse % 24
        if hour == 22:
            continue
        capacity = rng.randint(2, 4) if hour in PEAK else rng.choice((1, 1, 2, 3))
        count = min(capacity, demand[pulse])
        for delay in sorted(rng.sample(range(4, 15), count)):
            layout = rng.randrange(len(fleet))
            departures.append((1, 60 * hour + delay, layout, pulse))

    # Each side of a transfer selects a car from the same catalogue independently.
    tables = (tuple(runs), tuple(calls), tuple(departures), cars, cars)
    edges = ((0, 1, 3), (1, 1, 3), (2, 2, 1), (0, 3, 1))
    return tables, edges, 2
