"""Signed seat capacity on a corridor shared by several bus lines."""

from collections import Counter
from heapq import heapify, heapreplace
from itertools import accumulate


def generate(seed, n, horizon):
    if not (0 <= n <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid trip count or horizon")
    if n == 0:
        return horizon, ()

    state = seed & ((1 << 64) - 1)

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return state * limit >> 64

    # Each record gives normal and peak headways, running time and seat options.
    # Units are 90-second signal cycles from a service day starting at 05:00.
    routes = (
        (8, 5, 12, (32, 36, 36, 40)),
        (11, 7, 10, (38, 42, 42, 46)),
        (16, 9, 8, (45, 49, 49, 53)),
    )
    first = [4 + draw(routes[line // 2][0]) for line in range(6)]
    timetable = [(time, line) for line, time in enumerate(first)]
    heapify(timetable)

    trips = []
    latest = 0
    for _ in range(n):
        due, line = timetable[0]
        day, slot = divmod(due, 960)
        normal, busy, travel, fleet = routes[line // 2]
        inbound = line % 2 == 0
        morning = 80 <= slot < 160
        afternoon = 440 <= slot < 540
        peak = morning if inbound else afternoon

        # A delayed feeder may enter after a later scheduled vehicle. The
        # actual exit determines when its seats leave the corridor total.
        entry = due + draw(3)
        if draw(12) == 0:
            entry += 1 + draw(4)
        exit_at = entry + travel + draw(3) + (3 if morning or afternoon else 0)
        seats = 62 if peak and draw(4) == 0 else fleet[draw(len(fleet))]
        trips.append((entry, exit_at, seats if inbound else -seats))
        latest = max(latest, exit_at)

        gap = busy if peak else normal
        if slot + gap >= 700:
            following = (day + 1) * 960 + first[line]
        else:
            following = due + gap
        heapreplace(timetable, (following, line))

    # Preserve shared timestamps and allow coarse clocks to collapse short trips.
    span = latest + 4
    half = span // 2
    events = tuple(
        ((start * horizon + half) // span, (end * horizon + half) // span, seats)
        for start, end, seats in trips
    )
    return horizon, events


def direct(horizon, events):
    """Compute one balance per tick on a small reporting clock."""
    changes = [0] * (horizon + 1)
    for enter, leave, seats in events:
        changes[enter] += seats
        changes[leave] -= seats
    del changes[-1]
    histogram = Counter(accumulate(changes))
    return tuple(sorted(histogram.items()))
