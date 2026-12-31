"""Aggregate a scooter depot's charging demand in watts."""

from collections import Counter
from heapq import heapreplace
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    if not n:
        return horizon, ()
    draw = Random(seed).randrange
    ratings = tuple((90, 120, 150)[draw(3)] for _ in range(8 + draw(9)))
    # Earliest available minute followed by socket number breaks ties.
    free = [(0, i) for i in range(len(ratings))]
    records = []
    arrival = 0
    last = 0
    while len(records) < n:
        # A returning van unloads several scooters a few minutes apart.
        batch = draw(4, 12)
        for offset in range(batch):
            available, port = free[0]
            start = max(arrival + 2 * offset, available)
            power = ratings[port]
            if len(records) + 1 == n or draw(5) == 0:
                # A brief top-up ends before the power would be reduced.
                stop = start + draw(15, 51)
                records.append((start, stop, power))
            else:
                taper = start + draw(55, 161)
                stop = taper + draw(12, 41)
                records.append((start, stop, power))
                records.append((taper, stop, -(2 * power // 3)))
            heapreplace(free, (stop + draw(2, 7), port))
            last = max(last, stop)
            if len(records) == n:
                break
        arrival += draw(45, 111)
        if draw(8) == 0:
            arrival += draw(320, 521)

    # Tick t samples the instant t * last / horizon. Every occurrence of
    # a shared boundary maps to the same tick, including taper endpoints.
    events = tuple(((a * horizon + last - 1) // last,
                    (b * horizon + last - 1) // last, watts)
                   for a, b, watts in records)
    return horizon, events


def direct(horizon, events):
    changes = [0] * (horizon + 1)
    for begin, end, watts in events:
        changes[begin] += watts
        changes[end] -= watts
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
