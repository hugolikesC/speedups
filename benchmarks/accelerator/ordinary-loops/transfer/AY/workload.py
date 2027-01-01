"""Estimate magazine packing time for a range of delivery route sizes.

A publisher models loads from n orders down to one to estimate the mean
work per route. Each order contains the same number of copies. The crew
prepares a route, counts its copies and ties them into bundles. A partial
bundle takes as long to tie as a full one. The result is the sum of the
packing times in seconds across the trial loads.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    copies_per_order = rng.randint(1, 6)
    bundle_size = rng.choice((10, 12, 15, 18, 20, 24, 25, 30))
    setup_seconds = rng.randint(15, 45)
    count_seconds = rng.randint(1, 3)
    tie_seconds = rng.randint(5, 14)
    return (
        n - 1,
        copies_per_order,
        bundle_size,
        setup_seconds,
        count_seconds,
        tie_seconds,
    )


def total(last_index, copies_per_order, bundle_size, setup_seconds, count_seconds, tie_seconds):
    seconds = 0
    for index in range(last_index, -1, -1):
        copies = copies_per_order * (index + 1)
        bundles = (copies + bundle_size - 1) // bundle_size
        seconds += setup_seconds + copies * count_seconds + bundles * tie_seconds
    return seconds


def check(last_index, copies_per_order, bundle_size, setup_seconds, count_seconds, tie_seconds):
    loads = last_index + 1
    all_orders = loads * (loads + 1) // 2
    all_copies = all_orders * copies_per_order

    # After filling a given number of bundles, how many loads have
    # copies left and therefore need one more tie?
    ties = 0
    for packed in range(0, loads * copies_per_order, bundle_size):
        ties += loads - packed // copies_per_order
    return loads * setup_seconds + all_copies * count_seconds + ties * tie_seconds
