"""Credit postings across a network of sound booths."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    if any(type(v) is not int for v in (seed, n, horizon)):
        raise TypeError("integer settings required")
    if not (0 <= n <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("ledger size outside supported limits")

    rng = Random(seed)
    if horizon == 0:
        return 0, tuple((0, 0, rng.choice((2, 3, 5, -1))) for _ in range(n))

    day = 12 * 60
    days = (horizon + day - 1) // day
    events = []
    while len(events) < n:
        opening = rng.randrange(days) * day
        available = min(day, horizon - opening)
        kind = rng.randrange(10)
        if kind < 3:
            # Short drop-in sessions for retakes start on any minute.
            start = rng.randrange(available)
            length = rng.randrange(4, 16)
            rate, sessions = 2, 1
        else:
            # Bookable slots run from 09:00 to 21:00. Favour 17:00 to 20:00.
            slots = (available + 14) // 15
            if slots > 32 and rng.randrange(3):
                start = 15 * rng.randrange(32, min(44, slots))
            else:
                start = 15 * rng.randrange(slots)
            if kind < 7:
                length = rng.choice((15, 30, 45, 60))
                rate, sessions = 3, 1
            else:
                length = rng.choice((45, 60, 90, 120))
                rate, sessions = 5, rng.randint(2, 6)

        # A recurring show reserves the same local slot each week.
        for episode in range(sessions):
            base = opening + episode * 7 * day
            a = base + start
            if a >= horizon or len(events) == n:
                break
            b = min(a + length, base + day, horizon)
            events.append((a, b, rate))
            if len(events) == n:
                break

            posting = rng.randrange(16)
            if posting == 0:
                events.append((a, b, -rate))  # Full cancellation
            elif posting < 4:
                events.append((a, b, -1))  # Member discount
            elif posting == 4:
                # A failed take earns the fee back and one extra credit
                # for each affected minute.
                fault = rng.randrange(a, b)
                events.append((fault, min(b, fault + rng.randint(2, 10)), -rate - 1))
            elif posting < 9 and rate == 5 and b - a > 10:
                # A remote guest joins from a second booth after setup.
                events.append((a + 10, b, 2))
    return horizon, tuple(events)


def direct(horizon, events):
    """Dense minute-by-minute control for short reporting windows."""
    if not horizon:
        return ()
    changes = [0] * (horizon + 1)
    for a, b, rate in events:
        changes[a] += rate
        changes[b] -= rate
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
