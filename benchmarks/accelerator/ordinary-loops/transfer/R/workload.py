"""Estimate laundry costs as a hotel gradually reopens its rooms.

Each collection adds one bag to the previous load. Every bag contains
the same mix of sheets and towels. A load above the daytime piece limit
needs a second setup and a shift premium on every piece in that load.
All prices and totals are in cents.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_bags = rng.randint(2, 12)
    stop_bags = first_bags + n
    sheets = rng.randint(2, 6)
    towels = rng.randint(4, 12)
    pieces = sheets + towels
    daytime_loads = (n * rng.randint(35, 65) + 50) // 100
    piece_limit = (first_bags + daytime_loads - 1) * pieces + rng.randrange(pieces)
    setup = rng.randint(175, 900)
    per_sheet = rng.randint(35, 90)
    per_towel = rng.randint(15, 40)
    premium = rng.randint(3, 9)
    return (
        first_bags, stop_bags, sheets, towels, piece_limit,
        setup, per_sheet, per_towel, premium,
    )


def total(
    first_bags, stop_bags, sheets, towels, piece_limit,
    setup, per_sheet, per_towel, premium,
):
    cost = 0
    for bags in range(first_bags, stop_bags):
        if bags * (sheets + towels) > piece_limit:
            cost += 2 * setup + bags * (
                sheets * (per_sheet + premium) + towels * (per_towel + premium)
            )
        else:
            cost += setup + bags * (sheets * per_sheet + towels * per_towel)
    return cost


def check(
    first_bags, stop_bags, sheets, towels, piece_limit,
    setup, per_sheet, per_towel, premium,
):
    # Price all the laundry at ordinary rates, then add the shift costs.
    loads = stop_bags - first_bags
    all_bags = loads * (first_bags + stop_bags - 1) // 2
    first_late = max(first_bags, 1 + piece_limit // (sheets + towels))
    late_loads = max(0, stop_bags - first_late)
    late_bags = late_loads * (first_late + stop_bags - 1) // 2
    return (
        (loads + late_loads) * setup
        + all_bags * sheets * per_sheet
        + all_bags * towels * per_towel
        + late_bags * (sheets + towels) * premium
    )
