"""Total sightseeing boat ticket revenue in whole dollars.

The departure interval, first sale offset and gap between sales are in minutes.
One ticket sells at a time. A discount applies from the cutoff minute through
the last minute of each cycle. At departure the next cycle starts at full fare.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    period = rng.choice((15, 18, 20, 24))
    gap = rng.randint(3, 5)
    phase = rng.randrange(period)
    # Both fare windows last at least as long as the gap between sales.
    cutoff = period - rng.randint(5, 8)
    fare = rng.randint(10, 20)
    discount = rng.randint(2, 5)
    return n, gap, phase, period, cutoff, fare, discount


def total(n, gap, phase, period, cutoff, fare, discount):
    return sum(
        fare - discount if (gap * i + phase) % period >= cutoff else fare
        for i in range(n)
    )


def check(n, gap, phase, period, cutoff, fare, discount):
    # Count discounted sales by tracking minutes until the next departure.
    window = period - cutoff
    remaining = period - phase
    discounted = 0
    for _ in range(n):
        if remaining <= window:
            discounted += 1
        remaining -= gap
        if remaining <= 0:
            remaining += period
    return n * fare - discounted * discount
