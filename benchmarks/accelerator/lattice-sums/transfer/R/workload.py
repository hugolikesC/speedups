"""Estimate extra manifest review time for two shipment forecasts.

For each day, the warehouse predicts the number of pallets ready to ship.
The carrier independently predicts the pickup quantity. Both forecast
daily volumes in ten-millionths of a pallet and round down to whole pallets.
These are daily estimates, so a fractional part never carries into tomorrow.

If the two counts disagree, a clerk opens the manifest and checks every
warehouse pallet label. Sum those extra seconds across all days. Matching
counts need no review. The forecast with the smaller initial volume grows
slightly faster and overtakes the other. Long runs extrapolate this
synthetic growth model without limiting warehouse capacity.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    unit = 10_000_000
    initial = rng.randint(8 * unit, 80 * unit)
    # Growth near a quarter or three quarters of a pallet per day.
    # Both rates end in 1, 3, 7 or 9 ticks and have period 10,000,000 days.
    growth = rng.choice((unit // 4, 3 * unit // 4))
    growth += 10 * rng.randint(-100, 100) + rng.choice((1, 3, 7, 9))
    direction = rng.choice((-1, 1))
    lead = direction * rng.randint(28, 36) * (unit // 100)
    catch_up = direction * rng.choice((20, 30))
    warehouse = (growth, initial, unit)
    carrier = (growth + catch_up, initial - lead, unit)

    # Any four consecutive warehouse phases leave gaps below 0.251 of
    # a pallet. During the first thousand days the gap in forecasts stays
    # between 0.277 and 0.36, so each group of four has both outcomes.
    open_seconds = rng.randint(15, 60)
    label_seconds = rng.randint(2, 8)
    review = (open_seconds, 0, label_seconds, 0, 0, 0, 0, 0, 0, 0)
    return n, warehouse, "!=", carrier, review, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Walk the dispatch calendar and charge each manual review."""
    growth, volume, unit = left
    pickup_growth, pickup, scale = right
    setup, per_label = yes[0], yes[2]
    seconds = 0
    for day in range(n):
        pallets = volume // unit
        if pallets != pickup // scale:
            seconds += setup + pallets * per_label
        volume += growth
        pickup += pickup_growth
    return seconds
