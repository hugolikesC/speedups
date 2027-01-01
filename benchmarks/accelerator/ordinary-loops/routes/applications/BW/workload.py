"""Calculate a warehouse packing invoice in cents for a retail rollout.

The warehouse adds shops each day and ships more cartons per shop. A fixed
daily line fee stays in place when the per-carton tariff changes. The new
rate applies to every carton packed on the effective day and thereafter.
Dates are consecutive day numbers. The rollout and contract terms vary.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = rng.randint(1, 365)
    effective = start + rng.randint(1, max(1, min(n - 1, 60)))
    shops = rng.randint(80, 380)
    additions = rng.randint(1, 9)
    cartons = rng.randint(4, 16)
    extra = rng.randint(1, 3)
    old = rng.randint(45, 115)
    new = old + rng.choice((-6, -3, 4, 8, 12))
    fee = 100 * rng.randint(700, 4200)
    return n, start, effective, shops, additions, cartons, extra, old, new, fee


def total(n, start, effective, shops, additions, cartons, extra, old, new, fee):
    cost = 0
    for i in range(n):
        day = start + i
        destinations = shops + additions * i
        per_shop = cartons + extra * i
        rate = old if day < effective else new
        cost += fee + rate * destinations * per_shop
    return cost


def check(n, start, effective, shops, additions, cartons, extra, old, new, fee):
    # Expanding the two daily counts gives a quadratic carton volume.
    def packed(days):
        indices = days * (days - 1) // 2
        squares = days * (days - 1) * (2 * days - 1) // 6
        return (
            shops * cartons * days
            + (shops * extra + additions * cartons) * indices
            + additions * extra * squares
        )

    before = packed(min(n, max(0, effective - start)))
    return fee * n + old * before + new * (packed(n) - before)
