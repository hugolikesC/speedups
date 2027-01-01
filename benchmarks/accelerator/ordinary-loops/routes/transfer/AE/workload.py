"""Count minutes when a bus and a tram both depart the interchange.

Each service has a timetable covering n intervals from the start of the
operating day. The seed sets the headways and the first departure times
in minutes. A late start can drop up to a quarter of a service's departures.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Keep scaled closing times within the minute limit. A one-minute
    # headway leaves the closing time equal to n even on the longest runs.
    limit = max(1, 10_000_000 // max(n, 1))
    bus_gap = min(limit, rng.choice((5, 6, 8, 10)))
    tram_gap = min(limit, rng.choice((3, 4, 5, 6)))

    # Open within the first half hour and skip at most n//4 whole intervals.
    bus_first = rng.randrange(min(30, (n // 4 + 1) * bus_gap))
    tram_first = rng.randrange(min(30, (n // 4 + 1) * tram_gap))
    return (bus_first, n * bus_gap, bus_gap, tram_first, n * tram_gap, tram_gap)


def total(bus_first, bus_stop, bus_gap, tram_first, tram_stop, tram_gap):
    buses = range(bus_first, bus_stop, bus_gap)
    trams = range(tram_first, tram_stop, tram_gap)
    matches = 0
    for minute in buses:
        if minute in trams:
            matches += 1
    return matches


def check(bus_first, bus_stop, bus_gap, tram_first, tram_stop, tram_gap):
    """Search one common cycle, then count repetitions of its shared departure."""
    start = max(bus_first, tram_first)
    stop = min(bus_stop, tram_stop)
    a, b = bus_gap, tram_gap
    while b:
        a, b = b, a % b
    cycle = bus_gap // a * tram_gap
    for minute in range(start, min(stop, start + cycle)):
        if (minute - bus_first) % bus_gap == 0 and (minute - tram_first) % tram_gap == 0:
            return 1 + (stop - 1 - minute) // cycle
    return 0
