"""Synthetic crane hire ledger and a short-calendar reference calculation."""

from collections import Counter
from itertools import accumulate
from random import Random


def _opening(day):
    """Hour zero is Monday at 6 am. Skip weekends when scheduling starts."""
    weeks, weekday = divmod(day, 5)
    return 24 * (7 * weeks + weekday)


def generate(seed, n, horizon):
    """Return exactly n hourly billing entries in project order."""
    rng = Random(seed)
    last = max(0, horizon - 1)
    weeks, tail = divmod(last // 24 + 1, 7)
    weekdays = weeks * 5 + min(tail, 5)
    entries = []
    while len(entries) < n:
        days = rng.randint(1, min(10, weekdays))
        first = rng.randrange(weekdays - days + 1)
        premium = 5 * rng.randrange(-3, 7)
        for job in range(rng.randint(3, 10)):
            if job == 0:
                # The main crane stays on hire overnight between lift days.
                start = min(last, _opening(first) + rng.randrange(3))
                end = min(horizon, _opening(first + days - 1) + rng.choice((8, 10, 12)))
                rate = rng.choice((360, 450, 580, 720)) + premium
            else:
                day = first + rng.randrange(days)
                start = min(last, _opening(day) + rng.choice((0, 1, 1, 2, 3, 5, 7)))
                end = min(horizon, start + rng.choice((4, 4, 6, 8, 8, 10)))
                rate = rng.choice((120, 155, 190, 230, 285)) + premium
            entries.append((start, end, rate))

            # An early return reverses up to three already billed hours.
            if len(entries) < n and end - start > 1 and rng.randrange(8) == 0:
                hours = rng.randint(1, min(3, end - start - 1))
                entries.append((end - hours, end, -rate))
            if len(entries) == n:
                break
    return horizon, tuple(entries)


def direct(horizon, events):
    """Count net hourly charges on a small calendar only."""
    changes = [0] * (horizon + 1)
    for start, end, rate in events:
        changes[start] += rate
        changes[end] -= rate
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
