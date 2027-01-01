"""Calculate assembly charges in cents for a pair of parts feeders.

Both feeders draw one part per cycle from equal-sized trays numbered
from zero. The two starting counts record parts already drawn on each
side. The station assembles a pair only when both tray numbers agree.
It sets mismatches aside without charge and both feeders advance.

If one feeder is two parts ahead and each tray holds four parts,
exactly two of every four consecutive pairs share a tray number.

>>> total(8, 4, 1, 3, 15)
60
>>> total(1, 4, 2, 4, 15)
0
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    tray_size = rng.choice((4, 5, 6, 8))
    left_used = rng.randrange(tray_size)
    lead = rng.randint((tray_size + 3) // 4, 3 * tray_size // 4)
    right_used = left_used + lead
    if rng.randrange(2):
        left_used, right_used = right_used, left_used
    pair_cents = rng.randint(4, 28)
    return n, tray_size, left_used, right_used, pair_cents


def total(cycles, tray_size, left_used, right_used, pair_cents):
    return sum(
        pair_cents
        if (left_used + tick) // tray_size == (right_used + tick) // tray_size
        else 0
        for tick in range(cycles)
    )


def check(cycles, tray_size, left_used, right_used, pair_cents):
    """Move the two feeders forward one pocket at a time."""
    left_tray, left_pos = divmod(left_used, tray_size)
    right_tray, right_pos = divmod(right_used, tray_size)
    assembled = 0
    for _ in range(cycles):
        if left_tray == right_tray:
            assembled += 1
        left_pos += 1
        right_pos += 1
        if left_pos == tray_size:
            left_tray += 1
            left_pos = 0
        if right_pos == tray_size:
            right_tray += 1
            right_pos = 0
    return assembled * pair_cents
