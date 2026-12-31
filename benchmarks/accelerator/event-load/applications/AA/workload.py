"""Busy print engines across production shifts."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not (0 <= n <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("job count or horizon outside supported range")
    if n == 0:
        return horizon, ()

    # Integer sampling keeps job specifications independent of clock resolution.
    state = (seed * 104729 + 8191) % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    # Engines in each bank share a feeder. An order may use several
    # engines there but the next order waits for the feeder to be free.
    capacity = (4, 2, 1)
    sheets_per_minute = (100, 65, 30)
    ready = [draw(301) for _ in capacity]
    stock = [-1, -1, -1]
    logs = ([], [], [])
    day = 24 * 3600
    lunch = 4 * 3600
    restart = lunch + 1800
    closing = 9 * 3600

    for _ in range(n):
        bank = min(range(3), key=ready.__getitem__)
        kind = draw(10)
        if kind < 3:
            sheets = 20 + draw(280)
        elif kind < 8:
            sheets = 300 + draw(1500)
        else:
            sheets = 1800 + draw(3001)
        engines = min(capacity[bank], (sheets + 1199) // 1200)
        rate = engines * sheets_per_minute[bank]
        run = (60 * sheets + rate - 1) // rate

        paper = 0 if draw(2) else 1 + draw(3)
        setup = 0 if paper == stock[bank] else 90 + draw(181)
        stock[bank] = paper
        free = ready[bank]
        local = free % day
        finish = local + setup + run
        # Time zero is opening. Hold an indivisible job and its setup
        # for the next work period if either would cross a closure.
        if local < restart and finish > lunch:
            free += restart - local
        elif finish > closing:
            free += day - local
        start = free + setup
        ready[bank] = start + run
        logs[bank].append((start, ready[bank], engines))

    # Concatenate the controllers' own logs, retaining their separate
    # orders. A common floor map preserves equality at shared boundaries.
    elapsed = max(log[-1][1] for log in logs if log)
    events = tuple((start * horizon // elapsed, end * horizon // elapsed, engines)
                   for log in logs for start, end, engines in log)
    return horizon, events


def direct(horizon, events):
    """Dense reference for small reporting horizons."""
    if not horizon:
        return ()
    changes = [0] * (horizon + 1)
    for start, end, engines in events:
        changes[start] += engines
        changes[end] -= engines
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
