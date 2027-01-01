"""Total the daily fees for a block of shelves in a rolling storage system.

Each shelf rolls from its numbered position to a service bay at address
zero once a day. The charge in microcredits combines a fixed fee per
shelf with a rate per position travelled. The block starts at address
base and covers span consecutive shelves.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.randint(0, 10)
    fee = rng.randint(2, 12)
    rate = rng.randint(1, 5)
    return base, n, fee, rate


def total(base, span, fee, rate, /):
    return sum(fee + rate * address for address in range(base, base + span))


def check(base, span, fee, rate, /):
    # Pair the block with a reversed copy. Each pair of addresses sums
    # to twice the starting address plus span minus one.
    pair_fee = 2 * fee + rate * (2 * base + span - 1)
    return span * pair_fee // 2
