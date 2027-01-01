"""Price a 3D print shop's order list, from the largest part count down to one.

Each order needs its own colour, sold in bundles of one-kilogram spools.
The shop pays for each full bundle and pays a recycler per unused gram.
All prices and the combined bill are in tenths of a cent.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    grams_per_part = rng.randint(35, 220)
    spools = rng.choice((2, 3, 4, 6, 8))
    spool_price = rng.randint(140, 280) * 100
    recycling_rate = rng.randint(1, 4)
    return n, grams_per_part, 1000 * spools, spool_price * spools, recycling_rate


def total(largest_order, grams_per_part, bundle_grams, bundle_price, recycling_rate):
    bill = 0
    for parts in range(largest_order, 0, -1):
        bundles = (parts * grams_per_part + bundle_grams - 1) // bundle_grams
        unused = bundles * bundle_grams - parts * grams_per_part
        bill += bundles * bundle_price + unused * recycling_rate
    return bill


def check(largest_order, grams_per_part, bundle_grams, bundle_price, recycling_rate):
    # Count orders needing the first bundle, then the second, and so on.
    purchased = 0
    for covered in range(0, largest_order * grams_per_part, bundle_grams):
        purchased += largest_order - covered // grams_per_part
    parts_printed = largest_order * (largest_order + 1) // 2
    recycled = purchased * bundle_grams - parts_printed * grams_per_part
    return purchased * bundle_price + recycled * recycling_rate
