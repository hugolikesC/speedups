"""Count distinct batch labels on both a production and a packing audit list.

Production checks batches in issue order. Packing checks from newest to
oldest. Their oldest serials are close and their sampling gaps can differ.
On very large runs both teams check consecutive batches, with production
ending just before serial n and packing starting at n. Count each shared
batch once.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(100, 9999)
    oldest = first + rng.choice((0, 0, -5, -2, 1, 3, 6))
    # Keep every generated bound other than n within the parameter limit.
    max_gap = min(9, (10**7 - max(first, oldest)) // max(1, n))
    if not max_gap:
        return first, n, 1, n, oldest - 1, -1
    forward = rng.randint(1, max_gap)
    gap = rng.randint(1, max_gap)
    latest = oldest + (n - 1) * gap
    return first, first + n * forward, forward, latest, oldest - gap, -gap


def total(first, stop, forward, latest, before, backward):
    production = range(first, stop, forward)
    packing = range(latest, before, backward)
    return sum(label in packing for label in production)


def check(first, stop, forward, latest, before, backward):
    # Test each serial in one period of the two sampling schedules.
    # The product is a common period even when the gaps share a factor.
    low = max(first, before + 1)
    high = min(stop - 1, latest)
    period = forward * -backward
    matches = 0
    for label in range(low, min(low + period, high + 1)):
        if (label - first) % forward == 0 and (latest - label) % -backward == 0:
            matches += 1 + (high - label) // period
    return matches
