"""Total festival ticket receipts after fully funded batch discounts."""

from math import isqrt


def total(n, first, growth, price, discount, budget):
    """The first k releases sell k * (growth*k + b) / 2 tickets.

    The positive growth makes the funded releases a prefix. Inverting
    that increasing quadratic gives the last affordable release count.
    Flooring the square root is exact here because the remaining steps
    subtract an integer and divide down by a positive integer.
    """
    b = 2 * first - growth
    sold = n * (growth * n + b) // 2
    capacity = budget // discount
    if capacity >= sold:
        return sold * (price - discount)
    if capacity < first:
        return sold * price

    k = (isqrt(b * b + 8 * growth * capacity) - b) // (2 * growth)
    funded = k * (growth * k + b) // 2
    return sold * price - funded * discount
