"""Price a run of consecutive decimal serial labels in hundredths of a cent.

Each label costs a fixed fee plus the price of every printed digit, including
leading zeroes. The serials start at first and must fit the specified width
without wrapping. Sample prices reflect the ink used by a seven-segment font.
"""

from itertools import accumulate
from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = rng.randint(6, 10)
    first = rng.randrange(10 ** (width - 1))
    per_segment = rng.randint(1, 3)
    prices = [per_segment * bars for bars in (6, 2, 5, 5, 4, 5, 6, 3, 7, 6)]
    fee = rng.randint(5, 15)
    return first, n, width, prices, fee


def total(first, n, width, prices, fee):
    if n == 0:
        return 0
    prefix = list(accumulate(prices, initial=0))

    def ink_before(stop):
        cost = 0
        place = 1
        for _ in range(width):
            # Each digit repeats 'place' times in one cycle from 0 to 9.
            # The final cycle has some whole runs and one partial run.
            cycles, tail = divmod(stop, 10 * place)
            digit, copies = divmod(tail, place)
            cost += place * (cycles * prefix[10] + prefix[digit])
            cost += copies * prices[digit]
            place *= 10
        return cost

    return n * fee + ink_before(first + n) - ink_before(first)


def check(first, n, width, prices, fee):
    cost = 0
    for number in range(first, first + n):
        cost += fee
        for digit in str(number).zfill(width):
            cost += prices[int(digit)]
    return cost
