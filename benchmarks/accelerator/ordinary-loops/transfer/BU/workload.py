"""Forecast a solar array's export credit as output rises on a clear morning.

The meter reports watt-hours each minute. The first minute ending above the
energy quota and every later minute earn a reduced rate on the whole reading.
Rates are cents per kilowatt-hour, so the bill keeps thousandths of a cent.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_wh = rng.randint(15, 110)
    rise_wh = rng.randint(1, 4)
    rate = rng.randint(8, 24)
    discount = rng.randint(2, rate // 2)

    # Place the quota on a meter boundary or inside the following minute.
    low = (n + 2) // 3
    minutes = rng.randint(low, max(low, 2 * n // 3))
    quota_wh = minutes * first_wh + rise_wh * minutes * (minutes - 1) // 2
    if rng.randrange(2):
        quota_wh += rng.randrange(first_wh + minutes * rise_wh)
    return n, first_wh, rise_wh, min(quota_wh, 10**15), rate, discount


def total(minutes, first_wh, rise_wh, quota_wh, rate, discount):
    credit = 0
    for minute in range(minutes):
        energy = first_wh + minute * rise_wh
        # Each pair of readings from opposite ends has the same sum.
        # Compare twice the cumulative export with twice the quota.
        if (minute + 1) * (first_wh + energy) <= 2 * quota_wh:
            credit += energy * rate
        else:
            credit += energy * (rate - discount)
    return credit


def check(minutes, first_wh, rise_wh, quota_wh, rate, discount):
    # Accumulate meter readings and deduct the discount once at settlement.
    exported = 0
    discounted = 0
    reading = first_wh
    for _ in range(minutes):
        exported += reading
        if exported > quota_wh:
            discounted += reading
        reading += rise_wh
    return exported * rate - discounted * discount
