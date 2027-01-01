"""Count pairs of spare parts a stockroom might want to store together.

Each order line records a calendar day number and a decimal part code.
The last digit identifies a variant and the preceding digits its category.
Two different parts in one category qualify if ordered one day apart.
Count each pair once across the entire log, even if the order reverses.
"""

from collections import defaultdict
from math import isqrt
from random import Random


def generate(seed, n):
    """Sample n unsorted weekday orders, favoring four common categories."""
    rng = Random(seed)
    trading_days = 3 + n // 48
    categories = max(4, isqrt(n))
    days = []
    parts = []
    for _ in range(n):
        workday = rng.randrange(trading_days)
        days.append(workday + 2 * (workday // 5))  # Skip weekends.
        pool = 4 if rng.randrange(4) == 0 else categories
        category = 10 + rng.randrange(pool)
        parts.append(10 * category + rng.randrange(10))
    return days, parts


def total(days, parts):
    ordered = defaultdict(set)
    for day, part in zip(days, parts):
        ordered[day, part // 10].add(part)

    pairs = set()
    for (day, category), today in ordered.items():
        tomorrow = ordered.get((day + 1, category))
        if not tomorrow:
            continue
        # Each category has at most ten variants, regardless of order volume.
        for a in today:
            for b in tomorrow:
                if a != b:
                    pairs.add((a, b) if a < b else (b, a))
    return len(pairs)


def check(days, parts):
    """Compare individual lines in either date order, starting with the lower code."""
    lines = list(zip(days, parts))
    pairs = {
        (a, b)
        for first, a in lines
        for second, b in lines
        if a < b and a // 10 == b // 10 and abs(first - second) == 1
    }
    return len(pairs)
