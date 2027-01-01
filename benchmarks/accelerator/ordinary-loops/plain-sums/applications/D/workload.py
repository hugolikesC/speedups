"""Compute one day's storage cost for consecutive shelves in a model archive.

A cart starts at shelf zero and visits each rented shelf separately. The
daily charge in microcredits includes a flat fee per shelf and a travel
charge proportional to its absolute shelf index. The distant block tests
the same tariff at a synthetic offset of ten billion shelf positions.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    first = rng.randint(0, 4)
    if distant:
        first += 10**10
    stop = first + n
    fee = rng.randint(1, 5)
    rate = rng.randint(1, 5)
    return first, stop, fee, rate


def total(first, stop, fee, rate):
    return sum(fee + rate * shelf for shelf in range(first, stop))


def check(first, stop, fee, rate):
    """Every shelf costs the first price plus one rate per additional step."""
    count = stop - first
    first_price = fee + rate * first
    extra_steps = count * (count - 1) // 2
    return count * first_price + rate * extra_steps
