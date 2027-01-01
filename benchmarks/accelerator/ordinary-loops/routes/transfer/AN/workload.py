"""Count illuminated bits along a row of binary bin labels.

Bins are numbered from zero through n - 1. Each display lights one
indicator per set bit of its bin number. The rack layout determines
how many sides of each bin carry identical displays. Bin zero stays dark.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    displays = rng.randint(1, 4)
    return n, displays


def total(n, displays):
    result = 0
    for label in range(n):
        value = label
        while value:
            value, digit = divmod(value, 2)
            result += displays * digit
    return result


def check(n, displays):
    """Count the bits on one face by removing complete binary blocks."""
    lit = 0
    while n:
        width = n.bit_length() - 1
        block = 1 << width
        # In labels 0 through block - 1, each bit is on half the time.
        lit += width * (block // 2)
        # Remaining labels have one extra leading bit. Their lower bits
        # start again at zero, so the next pass can count them.
        n -= block
        lit += n
    return displays * lit
