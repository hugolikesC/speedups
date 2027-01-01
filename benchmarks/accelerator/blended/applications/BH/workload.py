"""Courier charges in cents for pet food runs to a growing rescue centre.

Each dispatch must cover its own forecast in whole bags. Extra food goes
to the centre's reserve. A road closure changes the round trip for a
scheduled block of runs. The courier charges per kilometre, per bag carried
per kilometre and per bag unloaded. Bags beyond the first pallet earn a
handling discount. Some contracts give a further discount beyond two.
"""

from math import isqrt
from random import Random


def _discount(limit, saving):
    return ("if", "y", ">", 0, 1, -limit, ("*", saving, ("-", "y", limit)), 0)


def generate(seed, n):
    rng = Random(seed)
    first_kg = rng.randint(40, 90)
    added_kg = rng.randint(1, 4)
    bag_kg = rng.choice((10, 12, 15, 20))

    # The roots are the first and last affected dispatches, both inclusive.
    start = n * rng.randint(18, 35) // 100
    end = n * rng.randint(55, 78) // 100
    km = rng.randint(18, 64)
    detour = km + rng.randint(6, 20)
    route = ("if", "x", "<=", 1, -start - end, start * end, detour, km)

    driving = rng.randint(45, 80)
    freight = rng.randint(1, 3)
    handling = rng.randint(45, 70)
    travel = ("*", route, ("+", driving, ("*", freight, "y")))
    gross = ("+", travel, ("*", handling, "y"))

    pallet = rng.choice((12, 16, 20))
    credit = _discount(pallet, rng.randint(6, 14))
    if rng.randrange(2):
        credit = ("+", credit, _discount(2 * pallet, rng.randint(3, 8)))

    return n, added_kg, first_kg + bag_kg - 1, bag_kg, ("-", gross, credit)


def direct(n, a, b, d, expr):
    _, gross, credit = expr
    _, travel, unloading = gross
    _, route, rates = travel
    _, driving, load_rate = rates
    freight, handling = load_rate[1], unloading[1]

    # Recover the dates once so the loop uses a dispatch calendar.
    _, _, _, _, linear, product, detour, normal = route
    gap = isqrt(linear * linear - 4 * product)
    start, end = (-linear - gap) // 2, (-linear + gap) // 2
    tiers = credit[1:] if credit[0] == "+" else (credit,)
    rebates = []
    for tier in tiers:
        _, saving, (_, _, limit) = tier[6]
        rebates.append((limit, saving))

    kilograms = b - d + 1
    total = 0
    for run in range(n):
        full, remaining = divmod(kilograms, d)
        bags = full + (remaining != 0)
        km = detour if start <= run <= end else normal
        total += km * driving + bags * (km * freight + handling)
        for limit, saving in rebates:
            if bags > limit:
                total -= (bags - limit) * saving
        kilograms += a
    return total
