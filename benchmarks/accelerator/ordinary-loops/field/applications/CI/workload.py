"""Calculate a stamp machine's gross earnings in cents for one print run.

The machine stamps n consecutive serial numbers starting at first. Each
impression earns the fee at that digit's index in the price list. Serials
use ordinary decimal notation without padding, so zero takes one stamp.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randrange(10 ** rng.randint(1, 7))
    prices = rng.sample(range(1, 16), 10)
    return n, first, prices


def total(n, first, prices):
    return sum(
        prices[int(digit)]
        for serial in range(first, first + n)
        for digit in str(serial)
    )


def check(n, first, prices):
    # Count the impressions on each die before pricing them.
    counts = [0] * 10
    for serial in range(first, first + n):
        while True:
            serial, digit = divmod(serial, 10)
            counts[digit] += 1
            if serial == 0:
                break
    return sum(count * price for count, price in zip(counts, prices))
