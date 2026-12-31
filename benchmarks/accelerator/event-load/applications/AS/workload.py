"""Time spent at each number of people waiting for a ticket window."""

from collections import Counter
from heapq import heapreplace
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    """Generate n parties and quantize the full sales calendar to report ticks."""
    if not 0 <= n <= 200000 or not 0 <= horizon <= 10**15:
        raise ValueError("unsupported report size")
    if not n:
        return horizon, ()

    draw = Random(seed).randrange
    sizes = (1, 1, 1, 2, 2, 2, 2, 3, 3, 4, 5, 6)
    records = []
    clock = 0
    while len(records) < n:
        windows = 2 + draw(4)
        count = min(n - len(records), windows * (23 + draw(21)) + draw(windows))
        opening = clock + 300
        curtain = clock + 1800
        arrivals = []
        for ticket in range(count):
            if ticket < 1 + count // 8:
                arrival = clock + draw(300)
            elif draw(5) < 3:
                # A rush centered six minutes before curtain.
                arrival = curtain - 600 + draw(241) + draw(241)
            else:
                arrival = opening + draw(1500)
            people = sizes[draw(len(sizes))]
            service = 14 + 3 * people + draw(15)
            if draw(4) == 0:
                service += 25 + draw(46)  # Seat selection at the window.
            arrivals.append((arrival, ticket, people, service))

        # The queue issues numbered tickets to settle ties in arrival time.
        free = [(opening, booth) for booth in range(windows)]
        logs = [[] for _ in range(windows)]
        arrivals.sort()
        for arrival, _, people, service in arrivals:
            available, booth = free[0]
            called = max(arrival, available)
            heapreplace(free, (called + service, booth))
            logs[booth].append((arrival, called, people))
        for log in logs:
            records.extend(log)
        clock = max(curtain, max(free)[0]) + 600

    return horizon, tuple((a * horizon // clock, b * horizon // clock, people)
                          for a, b, people in records)


def direct(horizon, events):
    """Count people in line on each tick of a short report."""
    changes = [0] * (horizon + 1)
    for start, end, people in events:
        if start != end:
            changes[start] += people
            changes[end] -= people
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
