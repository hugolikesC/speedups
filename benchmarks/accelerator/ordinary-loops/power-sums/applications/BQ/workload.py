"""Accumulate the ninth raw moment of a recorder's sample times.

A fifth-degree calibration fit needs the inner product of the columns
for time to the fourth and fifth powers. This sum of ninth powers has
units of ticks to the ninth. Times are signed relative to a reference
pulse. A fixed calibration shift corrects the timestamps before the fit.
The sum is unnormalized, so an empty capture contributes zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.choice((-1, 1)) * rng.randint(10**8, 10**13)
    spacing = rng.choice((1, 2, 4, 8, 16, 32, 64))
    stop = first + n * spacing
    shift = rng.randint(-32, 32) if rng.randrange(2) else 0
    return first, stop, spacing, shift


def total(first, stop, spacing, shift=0):
    return sum(((tick + shift) ** 3) ** 3 for tick in range(first, stop, spacing))


def check(first, stop, spacing, shift=0):
    """Recover the power sums from differences at the two endpoints."""
    left = first + shift
    # The endpoint must be one full sample spacing past the last term.
    right = left + len(range(first, stop, spacing)) * spacing
    moments = []
    for k in range(1, 11):
        # Summing (x + spacing)**k - x**k cancels all interior terms.
        # Subtract the known powers below k-1 in the binomial expansion.
        remainder = right**k - left**k
        choose = 1
        for j, moment in enumerate(moments):
            remainder -= choose * spacing ** (k - j) * moment
            choose = choose * (k - j) // (j + 1)
        # The coefficient of x**(k-1) is k times the sample spacing.
        moments.append(remainder // (k * spacing))
    return moments[9]
