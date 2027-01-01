"""Budget weekly deliveries of a growing produce order, in cents.

A van takes up to its stated crate capacity. Larger orders go entirely by
freight, with a higher collection fee and lower handling cost per crate.
The order growth, vehicle capacity and both tariffs vary between contracts.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.randint(24, 60)
    first = capacity - rng.randint(2, 13)
    growth = rng.randint(2, 5)
    van_fee = 100 * rng.randint(45, 95)
    freight_fee = van_fee + 100 * rng.randint(65, 110)
    van_rate = rng.randint(110, 175)
    freight_rate = van_rate - rng.randint(20, 60)
    return n, first, growth, capacity, van_fee, van_rate, freight_fee, freight_rate


def total(n, first, growth, capacity, van_fee, van_rate, freight_fee, freight_rate):
    cost = 0
    for i in range(n):
        crates = first + growth * i
        cost += (
            van_fee + van_rate * crates
            if crates <= capacity
            else freight_fee + freight_rate * crates
        )
    return cost


def check(n, first, growth, capacity, van_fee, van_rate, freight_fee, freight_rate):
    # Count van deliveries through the last order that fits. The number
    # of crates in any prefix is an arithmetic series.
    van_weeks = min(n, 1 + (capacity - first) // growth)
    van_crates = van_weeks * (2 * first + (van_weeks - 1) * growth) // 2
    all_crates = n * (2 * first + (n - 1) * growth) // 2
    collections = van_weeks * van_fee + (n - van_weeks) * freight_fee
    handling = van_crates * van_rate + (all_crates - van_crates) * freight_rate
    return collections + handling
