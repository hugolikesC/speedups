"""Dinner vouchers for crews starting late shifts at a round-the-clock depot.

A new crew clocks in every few hours. Each member receives one meal if
the crew starts at or after the evening cutoff and before midnight.
Times use whole hours on a 24-hour clock. Prices and totals are in cents.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_hour = rng.randrange(24)
    gap_hours = rng.choice((3, 4, 6))
    cutoff = rng.choice((17, 18))
    crew_size = rng.randint(4, 20)
    meal_cents = 25 * rng.randint(28, 48)
    return n, first_hour, gap_hours, cutoff, crew_size, meal_cents


def total(n, first_hour, gap_hours, cutoff, crew_size, meal_cents):
    return sum(crew_size * meal_cents for i in range(n)
               if (gap_hours * i + first_hour) % 24 >= cutoff)


def check(n, first_hour, gap_hours, cutoff, crew_size, meal_cents):
    hour = first_hour
    vouchers = 0
    for _ in range(n):
        if hour >= cutoff:
            vouchers += crew_size
        hour += gap_hours
        if hour >= 24:
            hour -= 24
    return vouchers * meal_cents
