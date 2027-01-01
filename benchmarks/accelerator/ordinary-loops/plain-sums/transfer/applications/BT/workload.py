"""Find the peak number of guests in a room from an unordered door log.

Each entry is [minute, change], with +1 for an arrival and -1 for a
departure. The room starts empty. Departures free places before arrivals
at the same minute, and guests can still be present when the log ends.
"""

from collections import defaultdict
from random import Random


def generate(seed, n):
    rng = Random(seed)
    events = []
    # Visits start on five-minute boundaries and last up to an hour.
    # Allow roughly five new guests per slot in a busy room.
    slots = max(12, (n + 9) // 10)
    for _ in range(n // 2):
        arrival = 5 * rng.randrange(slots)
        departure = arrival + 5 * rng.randint(1, 12)
        events.append([arrival, 1])
        events.append([departure, -1])
    if n % 2:
        # One late guest stays beyond the end of the log.
        events.append([5 * rng.randrange(slots - 1, slots + 11), 1])
    rng.shuffle(events)
    return (events,)


def total(events):
    changes = defaultdict(int)
    for minute, delta in events:
        changes[minute] += delta

    # Within a minute occupancy falls, then rises. Only the counts on
    # either side can be peaks, so one net update per minute suffices.
    guests = peak = 0
    for minute in sorted(changes):
        guests += changes[minute]
        if guests > peak:
            peak = guests
    return peak


def check(events):
    # Sorting the individual pairs places -1 before +1 at each tie.
    guests = peak = 0
    for minute, delta in sorted(events):
        guests += delta
        peak = max(peak, guests)
    return peak
