"""Estimate scrap metal collection charges in cents across recycling centers.

Forecast loads rise by a fixed number of kilograms from one center to the
next. Each center fills its own bins and stores them in a single lane with
one exit. To collect the oldest bin first, each newer bin must move aside
and back. The hauler bills for each bin collected and each extra move.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    capacity_kg = rng.choice((300, 400, 500, 750, 1000))
    first_kg = rng.randint(capacity_kg, 4 * capacity_kg)
    step_kg = rng.randint(12, 85)
    pickup_cents = rng.randint(1400, 4200)
    move_cents = rng.randint(35, 175)
    return n, first_kg, step_kg, capacity_kg, pickup_cents, move_cents


def total(centers, first_kg, step_kg, capacity_kg, pickup_cents, move_cents):
    cents = 0
    for center in range(centers):
        bins = (first_kg + center * step_kg + capacity_kg - 1) // capacity_kg
        cents += pickup_cents * bins + move_cents * bins * (bins - 1)
    return cents


def check(centers, first_kg, step_kg, capacity_kg, pickup_cents, move_cents):
    # Extend the previous quote when the next load needs more capacity.
    # Each added bin blocks one more pickup than the bin before it did.
    load = first_kg
    covered = 0
    next_bin = pickup_cents
    quote = 0
    bill = 0
    for _ in range(centers):
        while load > covered:
            covered += capacity_kg
            quote += next_bin
            next_bin += 2 * move_cents
        bill += quote
        load += step_kg
    return bill
