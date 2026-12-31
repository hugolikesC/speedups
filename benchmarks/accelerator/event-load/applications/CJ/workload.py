"""Scheduled electrical demand for a ceramics workshop."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    """Return n metered intervals in kiln order, with power in watts."""
    if not n:
        return horizon, ()

    rng = Random(seed)
    firings = (n + 3) // 4
    # Normally six chambers per day. For coarse clocks, run more
    # chambers in parallel to keep at least 24 ticks per day if possible.
    days = min((firings + 5) // 6, max(1, horizon // 24))
    full, extra = divmod(firings, days)
    span = days * 96

    def tick(quarter):
        return (quarter * horizon + span // 2) // span

    events = []
    for kiln in range(full + bool(extra)):
        # A chamber retains its circuit ratings throughout its schedule.
        units = rng.randint(22, 48)
        main = 100 * units
        boost = 100 * ((3 * units + 2) // 4)
        finish = 100 * ((units + 1) // 2)
        fan = 10 * rng.randint(8, 22)
        shift = 20 + 2 * (kiln % 6)
        for day in range(days if kiln < full else extra):
            start = day * 96 + shift + rng.randrange(3)
            if rng.randrange(2):  # Bisque firing with longer drying.
                dry_end = start + rng.randint(6, 10)
                high_start = dry_end + rng.randint(20, 24)
                soak = high_start + rng.randint(4, 6)
            else:  # Glaze firing with a longer high-power finish.
                dry_end = start + rng.randint(2, 5)
                high_start = dry_end + rng.randint(16, 20)
                soak = high_start + rng.randint(9, 12)
            off = soak + rng.randint(2, 4)
            vent_end = off + rng.randint(12, 16)
            both_off = tick(soak)
            events.append((tick(start), tick(off), main))
            events.append((tick(start - 1), tick(vent_end), fan))
            events.append((tick(dry_end), both_off, boost))
            events.append((tick(high_start), both_off, finish))

    # The last meter export can stop part way through a firing's records.
    del events[n:]
    return horizon, tuple(events)


def direct(horizon, events):
    """Use a dense difference array for small clocks only."""
    if not horizon:
        return ()
    changes = [0] * (horizon + 1)
    for start, end, watts in events:
        changes[start] += watts
        changes[end] -= watts
    changes.pop()  # The horizon itself is outside the observation window.
    return tuple(sorted(Counter(accumulate(changes)).items()))
