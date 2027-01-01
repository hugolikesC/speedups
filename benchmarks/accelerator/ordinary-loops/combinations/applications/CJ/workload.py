"""Count passengers carried by the daily shuttle to a trailhead.

Requests repeat Monday through Sunday, with heavier demand on weekends.
Each rider needs one seat. The operator hires a minibus for the first
third of the season rounded down to whole days, then a larger coach.
Unfilled requests expire each day. A season shorter than three days
uses only the coach, and an empty season carries nobody.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = rng.randrange(7)
    minibus = rng.choice((16, 19, 22, 24))
    coach = rng.choice((39, 45, 49, 53))
    baseline = rng.randint(9, 23)
    requests = [baseline + lift + rng.randint(-4, 4)
                for lift in (0, 1, 5, 9, 18, 38, 28)]
    return n, requests, start, minibus, coach


def total(n, requests, start, minibus, coach):
    pivot = n // 3
    passengers = 0
    for day in range(n):
        cap = minibus if day < pivot else coach
        index = (start + day) % 7
        passengers += min(requests[index], cap)
    return passengers


def check(n, requests, start, minibus, coach):
    """Count each weekday's occurrences and subtract riders left behind."""
    weeks, tail = divmod(n, 7)
    early_weeks, early_tail = divmod(n // 3, 7)
    passengers = 0
    for weekday, demand in enumerate(requests):
        offset = (weekday - start) % 7
        days = weeks + (offset < tail)
        early = early_weeks + (offset < early_tail)
        passengers += days * demand
        passengers -= early * max(0, demand - minibus)
        passengers -= (days - early) * max(0, demand - coach)
    return passengers
