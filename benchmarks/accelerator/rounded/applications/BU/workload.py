"""Total spare-seat penalties across possible guest lists for a banquet.

The hall starts with confirmed guests and adds one equal-sized party per
scenario. Staff set whole tables and fill them in order. Each unused place
costs setup points, with a quadratic penalty for a sparse final table.
The total compares layouts over the same set of attendance scenarios.
"""

from random import Random


def generate(seed, n):
    draw = Random(seed)
    seats = draw.choice((6, 8, 10, 12))
    party = draw.randint(1, 4)
    confirmed = draw.randint(12, 72)
    setup = draw.randint(8, 24)
    sparse = draw.randint(1, 5)

    # Adding seats - 1 before floor division rounds the table count up.
    offset = confirmed + seats - 1
    # Expand setup * spare + sparse * spare squared, where
    # spare = seats * tables - confirmed - party * x.
    linear = setup - 2 * sparse * confirmed
    coefficients = (
        confirmed * (sparse * confirmed - setup),
        -party * linear,
        seats * linear,
        sparse * party * party,
        -2 * sparse * party * seats,
        sparse * seats * seats,
        0, 0, 0, 0,
    )
    return n, party, offset, seats, coefficients


def direct(n, a, b, d, c):
    confirmed = b - d + 1
    sparse = c[5] // (d * d)
    setup = c[2] // d + 2 * sparse * confirmed
    total = 0
    for x in range(n):
        guests = confirmed + a * x
        full, extra = divmod(guests, d)
        tables = full + (1 if extra else 0)
        spare = tables * d - guests
        total += spare * (setup + sparse * spare)
    return total
