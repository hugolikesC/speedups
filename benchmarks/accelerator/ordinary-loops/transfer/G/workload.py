"""Estimate paint demand for a studio choosing a batch of sculptures.

Large pieces need 36 minutes to paint, mostly in ochre with 3 mL of blue.
Small pieces need 30 minutes, mostly in blue with 2 mL of ochre. The studio
sums milliliters of both colors across feasible batches as the numerator
of an average that gives each pair of piece counts equal weight.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    large_ochre = rng.randint(18, 22)
    small_blue = rng.randint(11, 14)

    # Zero is a choice on each axis. Supplies cover a fraction of the
    # resources needed to paint every available piece of both sizes.
    large = max(0, n - 1)
    small = max(0, h - 1)
    minutes = (36 * large + 30 * small) * rng.randint(50, 52) // 100
    ochre_stock = (large_ochre * large + 2 * small) * rng.randint(58, 63) // 100
    blue_stock = (3 * large + small_blue * small) * rng.randint(58, 63) // 100
    return (
        n, h, large_ochre, small_blue,
        min(minutes, 10**15), min(ochre_stock, 10**15), min(blue_stock, 10**15),
    )


def total(large_choices, small_choices, large_ochre, small_blue, minutes,
          ochre_stock, blue_stock):
    paint = 0
    for large in range(large_choices):
        for small in range(small_choices):
            if (
                36 * large + 30 * small <= minutes
                and large_ochre * large + 2 * small <= ochre_stock
                and 3 * large + small_blue * small <= blue_stock
            ):
                paint += (large_ochre + 3) * large + (small_blue + 2) * small
    return paint


def check(large_choices, small_choices, large_ochre, small_blue, minutes,
          ochre_stock, blue_stock):
    # For each small-piece count, all large-piece counts from zero
    # through the tightest limit are feasible. Sum each color separately.
    ochre = 0
    blue = 0
    for small in range(small_choices):
        last = min(
            large_choices - 1,
            (minutes - 30 * small) // 36,
            (ochre_stock - 2 * small) // large_ochre,
            (blue_stock - small_blue * small) // 3,
        )
        if last >= 0:
            batches = last + 1
            large_pieces = last * batches // 2
            small_pieces = small * batches
            ochre += large_ochre * large_pieces + 2 * small_pieces
            blue += 3 * large_pieces + small_blue * small_pieces
    return ochre + blue
