"""Project concession fees for advance snack bookings at sports venues.

The operator pays annual rent per stand and a handling fee per booking,
both in cents. Meeting the annual quota earns the bulk rate on every
booking that year. Both rates rise by the same number of cents each year.
Scenarios vary stand openings, demand growth and contract terms. Growth
continues at a constant pace without a capacity limit.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    stands = rng.randint(3, 20)
    openings = rng.randint(1, 4)
    demand = rng.randint(6, 30) * 100
    growth = rng.randint(1, 6) * 50
    quota = rng.randint(1, 12) * 10000
    rent = rng.randint(15, 75) * 10000
    regular = rng.randint(40, 100)
    bulk = regular - rng.randint(5, 20)
    increase = rng.randint(1, 4)
    return n, stands, openings, demand, growth, quota, rent, regular, bulk, increase


def total(n, stands, openings, demand, growth, quota, rent, regular, bulk, increase):
    fees = 0
    for i in range(n):
        active = stands + openings * i
        per_stand = demand + growth * i
        bookings = active * per_stand
        rate = bulk if bookings >= quota else regular
        fees += active * rent + bookings * (rate + increase * i)
    return fees


def check(n, stands, openings, demand, growth, quota, rent, regular, bulk, increase):
    """Price all years at the bulk rate and restore the early premium."""
    # Expand annual bookings into a + b*i + c*i**2.
    a = stands * demand
    b = stands * growth + openings * demand
    c = openings * growth

    # Annual bookings increase, so the regular tariff applies to a prefix.
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if a + mid * (b + c * mid) < quota:
            lo = mid + 1
        else:
            hi = mid

    def volume(years):
        first = years * (years - 1) // 2
        second = first * (2 * years - 1) // 3
        return a * years + b * first + c * second

    first = n * (n - 1) // 2
    second = first * (2 * n - 1) // 3
    # The sum of the cubed year indices is the square of their sum.
    escalation = increase * (a * first + b * second + c * first**2)
    leases = rent * (stands * n + openings * first)
    return leases + bulk * volume(n) + (regular - bulk) * volume(lo) + escalation
