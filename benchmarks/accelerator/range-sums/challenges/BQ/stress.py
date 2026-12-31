"""Exact stress cases for large nested ranges and affine offsets."""

from math import comb, factorial


def _falling(start, length):
    product = start
    for j in range(1, length):
        product = ("*", product, ("-", start, j))
    return product


def _squares(n):
    return n * (n + 1) * (2 * n + 1) // 6


def cases():
    x, y, z, w, v = (("var", i) for i in range(5))
    jobs = []

    # Each chosen ten-set has a unique maximum x. The other nine
    # positions can be arranged in 9! orders below it.
    n = 10**15
    jobs.append(("ninth falling", ((n,),), ("*", -1_000_000, _falling(x, 9)),
                 -1_000_000 * factorial(9) * comb(n, 10)))

    # At stop m = a + 8x the odd numbers sum to m^2. Removing 16x
    # per row leaves (a + 8x)(a - 8x), even when the result is negative.
    n = (1 << 49) - 1
    a = n + 1
    expr = ("-", ("+", ("*", 2, y), 1), ("*", 16, x))
    jobs.append(("eightfold shift", ((n,), (a, 8)), expr,
                 n * a * a - 64 * _squares(n - 1)))

    # y - x covers -x through a-1. Nonnegative arguments contribute
    # 8! C(a,9) per x. At -j the product is 8! C(j+7,8). Two sums
    # of the latter binomials yield C(n+8,10).
    n = 10**15 - 3
    a = n + 3
    jobs.append(("negative tail", ((n,), (a, 1)), _falling(("-", y, x), 8),
                 factorial(8) * (n * comb(a, 9) + comb(n + 8, 10))))

    # Exchange x and y on the common square. Only the strip y=n
    # survives. With j=n-x the strip contributes -j*(h-j)^2.
    n = 10**14 + 17
    a = n + 2
    h = a + 2 * n
    triangular = n * (n + 1) // 2
    expr = ("*", ("-", x, y), ("+", ("*", 2, z), 1))
    jobs.append(("one extra strip", ((n,), (n + 1, 0), (a, 1, 1)), expr,
                 -h * h * triangular + 2 * h * _squares(n) - triangular**2))

    # Simultaneously exchanging x with y and z with w reverses the
    # contribution and preserves all four bounds.
    n = 10**15 - 1
    bounds = ((n,), (n, 0), (n + 1, 3, 0), (n + 1, 0, 3, 0))
    jobs.append(("paired offsets", bounds, ("*", ("-", z, w), ("+", ("+", x, y), 1)), 0))

    # The five gaps x-y, y-z, z-w, w-v, v sum to x. Each factor
    # counts splits of a gap into two nonnegative parts. The ten
    # parts sum to less than n, giving C(n+9,10) possibilities.
    n = (1 << 48) + 37
    expr = ("+", v, 1)
    for outer, inner in ((w, v), (z, w), (y, z), (x, y)):
        expr = ("*", ("+", ("-", outer, inner), 1), expr)
    bounds = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    jobs.append(("split gaps", bounds, expr, comb(n + 9, 10)))

    # y=0 has no z values. For y=1 the seven z values each give a
    # sum of squares after the innermost odd-number sum.
    n = 10**12 + 11
    a = n + 4
    bounds = ((n,), (2, 0), (0, 0, 7), (a, 0, 0, 1), (1, 0, 0, 0, 1))
    expr = ("*", ("-", x, 1_000_000), ("+", ("*", 2, v), 1))
    jobs.append(("empty first branch", bounds, expr,
                 (comb(n, 2) - 1_000_000 * n) * sum(_squares(a + j) for j in range(7))))

    # The mean of x is t. The mean of 2y is t+1. A long constant
    # product magnifies the difference at both expression size limits.
    t = (1 << 48) + 7
    n, m = 2 * t + 1, t + 2
    expr = ("-", x, ("*", 2, y))
    for j in range(21):
        factor = ("*", 1_000_000, 999_999) if j < 8 else 1_000_000
        expr = ("*", factor, expr)
    jobs.append(("scaled imbalance", ((n,), (m, 0)), expr,
                 -n * m * 1_000_000**21 * 999_999**8))

    return tuple(jobs)
