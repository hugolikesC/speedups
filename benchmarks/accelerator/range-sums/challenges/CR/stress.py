"""Eight exact sums for nested ranges with non-unit slopes."""

from math import comb, factorial


def _four_parents(n):
    # For fixed x the three positions in [0, 2x] each average x.
    # The final stop therefore averages 1 + 18x over (2x + 1)^3 triples.
    # Expand the product and sum powers of x from zero through n - 1.
    s1 = comb(n, 2)
    s2 = (n - 1) * n * (2 * n - 1) // 6
    s3 = s1 * s1
    s4 = (n - 1) * n * (2 * n - 1) * (3 * n * n - 3 * n - 1) // 30
    return n + 24 * s1 + 120 * s2 + 224 * s3 + 144 * s4


def _two_offsets(n):
    # For a fixed x the next two ranges form a rectangle of size m by p.
    # Sum the constant, row and column contributions to its last stop.
    total = 0
    for x in (1, 2):  # At x = 0 the rectangle has no columns.
        m, p = n + 2 * x, 8 * x
        total += (n + 4 * x) * m * p + 5 * p * comb(m, 2) + 6 * m * comb(p, 2)
    return total


def _ordered_eight(n):
    # Pick nine positions below 2x. Take the largest as y and order the
    # other eight. If the nine positions touch k of the x adjacent pairs,
    # 9 - k pairs are full and each of 2k - 9 singletons has two choices.
    # Summing C(x,k) over x < n gives C(n,k+1).
    choices = sum(
        comb(n, k + 1) * comb(k, 9 - k) * 2 ** (2 * k - 9)
        for k in range(5, 10)
    )
    return factorial(8) * choices


def cases():
    x, y, z = ("var", 0), ("var", 1), ("var", 2)
    falling = y
    for shift in range(1, 8):
        falling = ("*", falling, ("-", y, shift))

    # For fixed x and y, twice z averages 3x + 2y. Only the unit
    # offset survives, but larger y still get more visits than smaller y.
    centered = ("-", ("*", 2, z), ("+", ("*", 3, x), ("*", 2, y)))
    signed = ("*", ("-", x, y), ("+", 1, centered))

    maximum = 10**15
    branch = 10**12 + 101
    chain = 10**15 - 13
    fan = 10**14 + 7
    empty = 10**12
    pairs = 10**14 + 3
    tilt = 10**13 + 19
    return (
        (
            "sevenfold ramp",
            ((maximum,), (0, 7)),
            1,
            7 * comb(maximum, 2),
        ),
        (
            "two routes to the last stop",
            ((branch,), (1, 3), (2, 5, 7)),
            1,
            # Summing 2 + 5x + 7y over y gives 2 + 68x + 93 C(x,2).
            2 * branch + 68 * comb(branch, 2) + 93 * comb(branch, 3),
        ),
        (
            "successive slopes",
            ((chain,), (0, 2), (0, 0, 3), (0, 0, 0, 4)),
            1,
            # The inner two loops give 4 C(3y,2). Summing over y < 2x
            # gives 36 C(2x,3) + 12 C(2x,2) before the outer sum.
            12 * comb(chain, 2) + 192 * comb(chain, 3) + 288 * comb(chain, 4),
        ),
        (
            "four parents",
            ((fan,), (1, 2), (1, 2, 0), (1, 2, 0, 0), (1, 8, 2, 3, 5)),
            1,
            _four_parents(fan),
        ),
        (
            "two large inner offsets",
            ((3,), (maximum, 2), (0, 8, 0), (maximum, 4, 5, 6)),
            1,
            _two_offsets(maximum),
        ),
        (
            "hidden empty range",
            ((empty,), (1, 0), (0, 0, 8), (empty, 2, 0, 7), (empty, 0, 3, 1, 6)),
            1,
            0,  # The second loop can only choose zero, so the third is empty.
        ),
        (
            "eight ordered predecessors",
            ((pairs,), (0, 2)),
            falling,
            _ordered_eight(pairs),
        ),
        (
            "uneven signed cancellation",
            ((tilt,), (1, 2), (1, 3, 2)),
            signed,
            # Pair y = x-t with y = x+t. Together they contribute -4t^2.
            -(tilt * tilt * (tilt * tilt - 1) // 3),
        ),
    )
