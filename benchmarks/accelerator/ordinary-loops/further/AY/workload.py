"""Count shelf orders for a batch of kitchen refits.

Each order must hold the requested number of standard storage tubs. A compact
shelf needs two mounting brackets and a wide shelf needs three. Only the
counts of each shelf type matter, regardless of where they are installed.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    compact_tubs = rng.randint(3, 5)
    wide_tubs = rng.randint(9, 12)
    # Zero shelves is one of the choices for each type.
    compact_stock = max(0, n - 1)
    wide_stock = max(0, h - 1)
    capacity = compact_stock * compact_tubs + wide_stock * wide_tubs
    full_mounts = 2 * compact_stock + 3 * wide_stock
    required = max(1, (capacity * rng.randint(31, 43) + 99) // 100)
    brackets = full_mounts * rng.randint(56, 69) // 100
    return n, h, compact_tubs, wide_tubs, required, brackets


def total(compact_end, wide_end, compact_tubs, wide_tubs, required, brackets):
    orders = 0
    for compact in range(compact_end):
        for wide in range(wide_end):
            if (
                compact_tubs * compact + wide_tubs * wide >= required
                and 2 * compact + 3 * wide <= brackets
            ):
                orders += 1
    return orders


def check(compact_end, wide_end, compact_tubs, wide_tubs, required, brackets):
    # Group by total shelf count. Replacing a compact shelf with a wide
    # one adds storage but consumes one more bracket.
    extra_tubs = wide_tubs - compact_tubs
    choices = 0
    for shelves in range(compact_end + wide_end - 1):
        shortage = required - shelves * compact_tubs
        upgrades = (shortage + extra_tubs - 1) // extra_tubs
        least_wide = max(0, shelves - compact_end + 1, upgrades)
        most_wide = min(shelves, wide_end - 1, brackets - 2 * shelves)
        choices += max(0, most_wide - least_wide + 1)
    return choices
