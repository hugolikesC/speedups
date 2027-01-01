"""Cost in cents of fitting numbered jigs with matching pairs of index pins.

Jigs are numbered from zero through n - 1. Each written digit d needs two
pins, each raised by 1 + ... + d millimetres. The shop charges a fixed fee
per pair plus a rate per millimetre of combined height. A zero digit needs
a flush pair, while jig zero is the blank reference and needs no pins.
The numbering base and both prices vary between orders.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.choice((2, 4, 5, 8, 10, 12))
    pair_fee = rng.randint(12, 80)
    per_mm = rng.randint(1, 6)
    return n, base, pair_fee, per_mm


def total(n, base, pair_fee, per_mm):
    result = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            result += pair_fee + per_mm * digit**2 + per_mm * digit
    return result


def check(n, base, pair_fee, per_mm):
    """Count how many pairs of each height occur at each digit position."""
    cost = 0
    place = 1
    while place < n:
        period = place * base
        cycles, tail = divmod(n, period)
        height = 0
        for digit in range(base):
            height += digit
            count = cycles * place + min(place, max(0, tail - digit * place))
            if digit == 0:
                # The first block of zeros represents omitted leading digits.
                count -= place
            cost += count * (pair_fee + 2 * height * per_mm)
        place = period
    return cost
