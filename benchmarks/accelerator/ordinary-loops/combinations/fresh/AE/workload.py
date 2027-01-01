"""Calculate a rental fleet's parking bill in cents over a run of days.

Each car needs one space. The lot bills for every block of spaces started
each day, even if just one car uses the block. The opening fleet parks on
day one and a fixed number of cars joins before each subsequent day.
No cars means no charge that day.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    spaces_per_block = rng.choice((5, 8, 10, 12, 20))
    opening_fleet = rng.randint(0, 4 * spaces_per_block)
    cars_added_daily = rng.randint(1, 6)
    block_cents = 50 * rng.randint(6 * spaces_per_block, 18 * spaces_per_block)
    return n, opening_fleet, cars_added_daily, spaces_per_block, block_cents


def total(days, opening_fleet, cars_added_daily, spaces_per_block, block_cents):
    cars = opening_fleet
    bill = 0
    for day in range(days):
        blocks = (cars + spaces_per_block - 1) // spaces_per_block
        bill += blocks * block_cents
        cars += cars_added_daily
    return bill


def check(days, opening_fleet, cars_added_daily, spaces_per_block, block_cents):
    """Charge once for each occupied block's first numbered space."""
    bill = 0
    for day in range(days):
        last_space = opening_fleet + day * cars_added_daily
        for first_space in range(1, last_space + 1, spaces_per_block):
            bill += block_cents
    return bill
