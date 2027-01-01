"""Print cost of consecutive invoice numbers, in millionths of a dollar.

The printer quotes a charge for each decimal digit based on ink coverage.
The batch starts at first and contains n numbers without leading zeros.
Invoice zero prints one zero. An empty batch costs nothing. The result is
the cost of the numbers alone, before rounding the bill to cents.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randrange(10 ** rng.randint(0, 8))
    charges = [rng.randint(8, 35) for _ in range(10)]
    return first, n, charges


def total(first, n, charges):
    prices = dict(zip("0123456789", charges))
    return sum(
        prices[digit]
        for number in range(first, first + n)
        for digit in str(number)
    )


def check(first, n, charges):
    """Peel off units numerically and always charge the last remaining digit."""
    cost = 0
    for offset in range(n):
        number = first + offset
        while number >= 10:
            number, digit = divmod(number, 10)
            cost += charges[digit]
        cost += charges[number]
    return cost
