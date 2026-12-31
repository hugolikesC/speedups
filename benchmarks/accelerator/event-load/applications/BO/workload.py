"""Electrical demand of aquarium display pumps over a controller log."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not (0 <= n <= 200_000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid log dimensions")
    if not n:
        return horizon, ()

    # Integer draws keep the synthetic controller settings reproducible.
    state = 1 + (seed * 104_729 + 37_511) % 2_147_483_646

    def draw(count):
        nonlocal state
        state = state * 48_271 % 2_147_483_647
        return state * count // 2_147_483_647

    banks = []
    for index in range(3 + draw(6)):
        main = (180, 250, 370, 550, 750, 1100)[draw(6)]
        quiet = main * (45 + 5 * draw(6)) // 100
        jets = (90, 150, 220, 300, 450)[draw(5)]
        transfer = (120, 180, 240, 370)[draw(4)]
        delay = 0 if index < 2 else 15 * (1 + draw(12))
        banks.append((main, quiet, jets, transfer, delay))

    # Seven entries per bank per day. The last bank may have a partial log.
    groups = (n + 6) // 7
    days = (groups + len(banks) - 1) // len(banks)
    span = days * 86_400
    half = span // 2
    events = []

    def log(start, stop, watts):
        # Round shared boundaries identically, even at coarse resolution.
        first = (start * horizon + half) // span
        last = (stop * horizon + half) // span
        events.append((first, last, watts))

    for group in range(groups):
        day, index = divmod(group, len(banks))
        if index == 0:
            opening = day * 86_400 + (540 + 30 * draw(3)) * 60
            closing = opening + (480 + 30 * draw(3)) * 60
            talk = opening + (180 + 5 * draw(4)) * 60
            resume = talk + (45 + 5 * draw(4)) * 60
        main, quiet, jets, transfer, delay = banks[index]
        on = opening - (20 + draw(21)) * 60
        off = closing + (10 + draw(21)) * 60
        log(on, off, main)
        log(talk, resume, quiet - main)

        for minute in (30, 150, 300, 420):
            start = opening + minute * 60 + delay
            log(start, start + (6 + draw(12)) * 60, jets)

        refill = off + (5 + draw(16)) * 60
        log(refill, refill + (8 + draw(13)) * 60, transfer)

    del events[n:]
    return horizon, tuple(events)


def direct(horizon, events):
    """Scan a dense difference array for small monitoring windows."""
    if not horizon:
        return ()
    changes = [0] * (horizon + 1)
    for start, stop, watts in events:
        changes[start] += watts
        changes[stop] -= watts
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
