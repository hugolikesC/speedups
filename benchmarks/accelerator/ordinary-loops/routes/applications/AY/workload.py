"""Quote painted identifiers for a run of numbered arithmetic tiles.

Below each decimal digit d the painter adds d rows of d dots to illustrate
its square. Quotes vary in cents per stencilled digit, per row aligned and
per dot painted. Tile zero is a blank. A zero within another identifier
still needs its stencil but no dots.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    return n, rng.randint(12, 35), rng.randint(2, 6), rng.randint(1, 3)


def total(n, stencil_fee, row_fee, dot_fee):
    result = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, 10)
            result += stencil_fee + row_fee * digit + dot_fee * digit**2
    return result


def check(n, stencil_fee, row_fee, dot_fee):
    counts = [0] * 10
    for label in range(1, n):
        for symbol in str(label):
            counts[int(symbol)] += 1

    rows = sum(digit * count for digit, count in enumerate(counts))
    dots = sum(digit * digit * count for digit, count in enumerate(counts))
    return sum(counts) * stencil_fee + rows * row_fee + dots * dot_fee
