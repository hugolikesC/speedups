"""Count total wheel travel in notches for a batch of stamped labels.

A numbering head stamps labels from zero through n - 1. Interchangeable
wheels have different numbers of symbols, which set the numbering base.
Each wheel advances from zero to its digit, then retraces the same path
to reset after stamping. The zero label requires no movement.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.choice((2, 8, 10, 12, 16, 26, 36))
    return n, base


def total(n, base):
    result = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            result += 2 * digit
    return result


def check(n, base):
    # Advance a separate label counter by one, carrying from the units wheel.
    digits = []
    outward = 0
    for _ in range(1, n):
        pos = 0
        while pos < len(digits) and digits[pos] == base - 1:
            digits[pos] = 0
            pos += 1
        if pos == len(digits):
            digits.append(1)
        else:
            digits[pos] += 1
        outward += sum(digits)
    return 2 * outward
