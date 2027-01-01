"""Count steel brackets punched in-house over n calendar days.

Assembly sends a repeating Monday-to-Sunday order schedule. A second
shift raises daily capacity after the first n // divisor days. Excess
orders go to a supplier that day, so no backlog carries over. Sunday has
no orders. If the first phase is empty, the extra shift starts at once.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    requests = [
        rng.randint(260, 380),
        rng.randint(400, 560),
        rng.randint(580, 760),
        rng.randint(470, 650),
        rng.randint(320, 500),
        rng.randint(80, 220),
        0,
    ]
    start = rng.randrange(7)
    divisor = rng.randint(2, 4)
    old = rng.randint(360, 440)
    new = old + rng.randint(150, 230)
    return n, requests, start, divisor, old, new


def total(n, requests, start, divisor, old, new):
    pivot = n // divisor
    brackets = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 7
        brackets += min(requests[index], cap)
    return brackets


def check(n, requests, start, divisor, old, new):
    # Group by weekday. Count all orders, then deduct both phases' overflow.
    period = len(requests)
    change = n // divisor
    orders = outsourced = 0
    for weekday, quantity in enumerate(requests):
        first = (weekday - start) % period
        visits = (n + period - 1 - first) // period
        early = (change + period - 1 - first) // period
        orders += visits * quantity
        outsourced += early * max(0, quantity - old)
        outsourced += (visits - early) * max(0, quantity - new)
    return orders - outsourced
