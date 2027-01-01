"""Quote a set of display cubes in graduated sizes, shipped fully assembled.

Each size uses a different colour of paper tape along all twelve edges.
The shop buys rolls in whole bundles, joins strips as needed and credits
leftovers for use on other jobs. Freight depends on the volume shipped.
Lengths are in centimetres and prices are in hundredths of a cent.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first_cm = rng.randint(8, 30)
    step_cm = rng.randint(1, 3)
    roll_cm = 25 * rng.randint(4, 12)
    rolls_per_bundle = rng.randint(2, 5)
    bundle_cm = roll_cm * rolls_per_bundle
    bundle_price = bundle_cm * rng.randint(45, 120)
    credit_per_cm = rng.randint(2, 10)
    freight_per_cm3 = rng.randint(1, 5)
    return n, first_cm, step_cm, bundle_cm, bundle_price, credit_per_cm, freight_per_cm3


def total(count, first_cm, step_cm, bundle_cm, bundle_price, credit_per_cm, freight_per_cm3):
    quote = 0
    for index in range(count):
        side = first_cm + step_cm * index
        bundles = (12 * side + bundle_cm - 1) // bundle_cm
        quote += (
            freight_per_cm3 * side**3
            + bundle_price * bundles
            - credit_per_cm * (bundle_cm * bundles - 12 * side)
        )
    return quote


def check(count, first_cm, step_cm, bundle_cm, bundle_price, credit_per_cm, freight_per_cm3):
    if count == 0:
        return 0

    # Count how many cubes need a first bundle, a second bundle, and so on.
    # A cube that uses exactly the available length needs no extra bundle.
    last_cm = first_cm + step_cm * (count - 1)
    packs = 0
    for available in range(0, 12 * last_cm, bundle_cm):
        covered = max(0, 1 + (available - 12 * first_cm) // (12 * step_cm))
        packs += count - covered

    # Expand the sum of cubed side lengths using the first three power sums.
    linear = count * (count - 1) // 2
    squared = linear * (2 * count - 1) // 3
    volume = (
        count * first_cm**3
        + 3 * first_cm**2 * step_cm * linear
        + 3 * first_cm * step_cm**2 * squared
        + step_cm**3 * linear**2
    )
    used_cm = 12 * (count * first_cm + step_cm * linear)
    net_pack_price = bundle_price - credit_per_cm * bundle_cm
    return freight_per_cm3 * volume + packs * net_pack_price + used_cm * credit_per_cm
