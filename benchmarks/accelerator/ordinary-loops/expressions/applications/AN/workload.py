"""Total packing fees in cents for a studio's series of art workshops.

Each student gets one supply bundle. Attendance grows by the same number
at each workshop. The supplier charges a fixed packing fee per workshop
and a separate fee for each bundle above the included allowance.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_class = rng.randint(8, 12)
    growth = rng.randint(2, 4)
    allowance = rng.choice((14, 16, 18, 20))
    packing_fee = rng.randrange(150, 401, 25)
    extra_fee = rng.randint(10, 35)
    return n, first_class, growth, allowance, packing_fee, extra_fee


def total(workshops, first_class, growth, allowance, packing_fee, extra_fee):
    cost = 0
    bundles = first_class
    for _ in range(workshops):
        cost += packing_fee
        if bundles > allowance:
            cost += (bundles - allowance) * extra_fee
        bundles += growth
    return cost


def check(workshops, first_class, growth, allowance, packing_fee, extra_fee):
    # Count excess bundles across all workshops and price them together.
    extras = sum(
        max(0, first_class + index * growth - allowance)
        for index in range(workshops)
    )
    return workshops * packing_fee + extras * extra_fee
