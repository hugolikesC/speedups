"""Budget the labor cost of watering greenhouse trays each morning.

After the first morning, the grower adds a fixed number of trays each day.
Each trip to fill a watering can costs the same number of cents, even
when the last few trays need only part of a can.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_trays = rng.randint(12, 80)
    daily_growth = rng.randint(1, 12)
    trays_per_can = rng.randint(6, 20)
    fill_cents = rng.randint(10, 45)
    return n, first_trays, daily_growth, trays_per_can, fill_cents


def total(days, first_trays, daily_growth, trays_per_can, fill_cents):
    cost = 0
    for day in range(days):
        trays = first_trays + daily_growth * day
        cans = (trays + trays_per_can - 1) // trays_per_can
        cost += cans * fill_cents
    return cost


def check(days, first_trays, daily_growth, trays_per_can, fill_cents):
    if days == 0:
        return 0

    # Count how many mornings require each successive trip. The next
    # trip first becomes necessary when the tray count exceeds capacity
    # already covered by all the preceding trips that morning.
    final_trays = first_trays + (days - 1) * daily_growth
    trips = 0
    for covered in range(0, final_trays, trays_per_can):
        if covered < first_trays:
            trips += days
        else:
            first_day_needed = (covered - first_trays) // daily_growth + 1
            trips += days - first_day_needed
    return trips * fill_cents
