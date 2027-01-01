"""What will daily greenhouse irrigation maintenance cost this season?

A grower opens more bays each day. The contractor charges a daily callout
and a price per active bay, both in cents. Within a set number of days
of peak harvest, inclusive, the bay price includes an overtime premium.

Fixtures vary the opening schedule, fees and harvest window. Day zero
starts the contract, so a negative peak means harvest peaked earlier.
Long runs extrapolate one season for arithmetic tests.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    initial = rng.randint(6, 48)
    daily = rng.randint(0, 3)
    peak = rng.randint(-5, min(n + 4, 180))
    radius = rng.randint(0, 14)
    callout = 100 * rng.randint(120, 360)
    regular = 25 * rng.randint(20, 64)
    premium = 25 * rng.randint(5, 16)
    return n, initial, daily, peak, radius, callout, regular, premium


def total(n, initial, daily, peak, radius, callout, regular, premium):
    bill = 0
    for i in range(n):
        bays = initial + daily * i
        if (i - peak)**2 <= radius**2:
            price = regular + premium
        else:
            price = regular
        bill += callout + bays * price
    return bill


def check(n, initial, daily, peak, radius, callout, regular, premium):
    # Count bay visits in the full contract and in the overlapping peak days.
    def visits(days):
        return days * initial + daily * days * (days - 1) // 2

    start = max(0, peak - radius)
    stop = min(n, peak + radius + 1)
    extra = visits(stop) - visits(start) if start < stop else 0
    return callout * n + regular * visits(n) + premium * extra
