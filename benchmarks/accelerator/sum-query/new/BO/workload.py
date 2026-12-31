"""Refundable deposits for compatible lens rental packages."""

from random import Random


SOURCE = "sum((lens[1] * rule[2] + (pack[2] + pack[3]) * rule[1]) * (hire[1] + hire[2] + hire[3] + rule[3]) for lens in lenses for hire in rentals if hire[0] == lens[2] for pack in packs if lens[3] == pack[1] for rule in policies if rule[0] == lens[0])"


def direct(data):
    lenses = data["lenses"]
    rentals = data["rentals"]
    packs = data["packs"]
    policies = data["policies"]
    return sum(
        (lens[1] * rule[2] + (pack[2] + pack[3]) * rule[1])
        * (hire[1] + hire[2] + hire[3] + rule[3])
        for lens in lenses
        for hire in rentals if hire[0] == lens[2]
        for pack in packs if lens[3] == pack[1]
        for rule in policies if rule[0] == lens[0]
    )


# Risk band, base replacement price in dollars, front filter thread in mm.
_CATALOG = (
    (1, 400, 58), (2, 900, 67), (3, 1800, 77), (2, 1100, 82),
    (1, 550, 67), (3, 2300, 82), (2, 1200, 77), (1, 350, 58),
)
_THREADS = (58, 67, 77, 82)
_DAYS = (1, 2, 2, 3, 3, 4, 7, 14)


def generate(seed, n):
    """Generate a rental history, lens stock, filter packs and policy records."""
    if type(n) is not int or n < 1 or n > 8192:
        raise ValueError("Expected 1 to 8192 rentals")
    bits = Random(seed).getrandbits
    first_mount = bits(2)
    rentals = []
    for i in range(n):
        mount = (first_mount + i) % 4
        duration = _DAYS[bits(3)]
        if bits(1):
            outward, inward = 1 + bits(1), 1 + bits(1)
        else:
            outward = inward = 0
        rentals.append((mount, duration, outward, inward))

    lenses = []
    for i in range((n + 1) // 2):
        band, base, thread = _CATALOG[i % len(_CATALOG)]
        mount = (first_mount + i + i // 4) % 4
        lenses.append((band, base + 5 * bits(5), mount, thread))

    packs = []
    for i in range((n + 2) // 3):
        thread = _THREADS[i % len(_THREADS)]
        # The serial distinguishes physical packs. Larger filters cost more.
        polarizer = 30 + 2 * (thread - 58) + bits(5)
        density = 40 + 2 * (thread - 58) + bits(6)
        packs.append((10000 + i, thread, polarizer, density))

    policies = []
    for i in range((n + 3) // 4):
        band = 1 + i % 3
        accessory_percent = 15 + 5 * bits(2)
        lens_percent = 5 + 5 * band + bits(3)
        release_days = 1 + bits(2)
        policies.append((band, accessory_percent, lens_percent, release_days))

    return {"lenses": tuple(lenses), "rentals": tuple(rentals),
            "packs": tuple(packs), "policies": tuple(policies)}
