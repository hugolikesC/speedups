"""Count placements of two identical sample boxes on distinct warehouse shelves.

A layout specifies how many two-shelf low bays and four-shelf high bays to
install, including the option to omit either kind. The loaded mass in kg and
the total run of shelving in cm must both fit. Each shelf has a distinct
position, and exchanging the boxes gives the same placement.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    low_kg = rng.randrange(65, 96, 5)
    high_kg = rng.randrange(160, 221, 5)
    low_cm = rng.choice((120, 135, 150, 165))
    high_cm = rng.choice((75, 80, 90, 100))

    # Size the storage zone for a planned share of each available stock.
    # These targets are in hundredths of a bay. Allow one of either kind
    # on its own when stocks are small.
    low_target = max(0, n - 1) * rng.randint(38, 53)
    high_target = max(0, h - 1) * rng.randint(38, 53)
    max_kg = min(10**15, (low_target * low_kg + high_target * high_kg) // 100)
    max_cm = min(10**15, (low_target * low_cm + high_target * high_cm) // 100)
    if n > 1:
        max_kg = max(max_kg, low_kg)
        max_cm = max(max_cm, low_cm)
    if h > 1:
        max_kg = max(max_kg, high_kg)
        max_cm = max(max_cm, high_cm)
    return n, h, low_kg, high_kg, low_cm, high_cm, max_kg, max_cm


def total(low_choices, high_choices, low_kg, high_kg, low_cm, high_cm, max_kg, max_cm):
    placements = 0
    for low in range(low_choices):
        for high in range(high_choices):
            if (
                low * low_kg + high * high_kg <= max_kg
                and low * low_cm + high * high_cm <= max_cm
            ):
                # The first factor is half the number of shelves.
                placements += (low + 2 * high) * (2 * low + 4 * high - 1)
    return placements


def check(low_choices, high_choices, low_kg, high_kg, low_cm, high_cm, max_kg, max_cm):
    placements = 0
    for high in range(high_choices):
        by_load = (max_kg - high * high_kg) // low_kg
        by_space = (max_cm - high * high_cm) // low_cm
        last_low = min(low_choices - 1, by_load, by_space)
        if last_low < 0:
            break

        # Count pairs inside one bay, then across two different bays.
        # Each high bay has six internal pairs. Two high bays give 16
        # cross-bay pairs, a mixed pair gives eight and two low bays four.
        high_only = 6 * high + 16 * (high * (high - 1) // 2)
        layouts = last_low + 1
        low_bays = layouts * last_low // 2
        low_bay_pairs = layouts * last_low * (last_low - 1) // 6
        placements += layouts * high_only + low_bays * (1 + 8 * high)
        placements += 4 * low_bay_pairs
    return placements
