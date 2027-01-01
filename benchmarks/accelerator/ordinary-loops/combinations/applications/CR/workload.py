"""How many same-day appointments can a records office accept?

Requests repeat weekly, starting with Monday at index zero. Saturdays
have lighter demand and Sundays have none. Each clerk handles a fixed
number of appointments per day. Unfilled requests do not carry over.

The old roster covers the first half, third or quarter of the plan,
rounded down to whole days. A short plan can use only the new roster.
The result counts accepted appointments across all n calendar days.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = rng.randrange(7)
    divisor = rng.choice((2, 3, 4))
    clerks = rng.randint(2, 5)
    slots = rng.randint(7, 11)
    old = clerks * slots
    new = (clerks + rng.choice((-1, 1, 2))) * slots

    typical = rng.randint(18, 42)
    requests = [typical + rng.randint(6, 15)]
    requests.extend(typical + rng.randint(-7, 6) for _ in range(4))
    requests.extend((typical // 2, 0))
    return n, divisor, old, new, start, requests


def total(n, divisor, old, new, start, requests):
    pivot = n // divisor
    accepted = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 7
        accepted += min(requests[index], cap)
    return accepted


def check(n, divisor, old, new, start, requests):
    # Group by weekday and subtract appointments refused under each roster.
    requested = refused = 0
    for weekday, demand in enumerate(requests):
        first = (weekday - start) % 7
        days = len(range(first, n, 7))
        early = len(range(first, n // divisor, 7))
        requested += days * demand
        refused += early * max(0, demand - old)
        refused += (days - early) * max(0, demand - new)
    return requested - refused
