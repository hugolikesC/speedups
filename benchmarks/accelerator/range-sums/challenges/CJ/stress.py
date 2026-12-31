"""Exact fixtures for dependent ranges with several contributing positions."""

from math import prod


def _weighted_square(lengths, slopes):
    # Give position x weight x. For a range of length n its weighted
    # mean is (2n-1)/3 and its variance is (n-2)(n+1)/18.
    mass = prod(n * (n - 1) // 2 for n in lengths)
    triple_mean = 6 + sum(a * (2 * n - 1) for a, n in zip(slopes, lengths))
    variance18 = sum(a * a * (n - 2) * (n + 1) for a, n in zip(slopes, lengths))
    return mass * (2 * triple_mean**2 + variance18) // 18


def _needle(x):
    # Only x = 7 survives. The balanced core has 13 leaves and depth 5.
    f = [x] + [("-", x, r) for r in range(1, 7)]
    left = ("*", ("*", f[0], f[1]), ("*", f[2], f[3]))
    right = ("*", ("*", f[4], f[5]), f[6])
    expr = ("*", left, right)
    for _ in range(19):
        expr = ("*", -1000000, expr)
    return expr


def cases():
    i, j, k, l, m = (("var", index) for index in range(5))
    limit = 10**15
    odd = ("+", ("*", 2, k), 1)

    # Summing the first S odd numbers gives S squared, including S = 0.
    p, q = limit - 1, limit
    u, v = p * (p - 1) // 2, q * (q - 1) // 2
    rectangle = (64 * q * (p * (p - 1) * (2 * p - 1) // 6)
                 + 48 * u * v + 9 * p * (q * (q - 1) * (2 * q - 1) // 6))

    # The four binary positions select each offset from 0 through 15.
    # Horner form of (m + 1)^6 - m^6 has degree five.
    difference = 6
    for coefficient in (15, 20, 15, 6, 1):
        difference = ("+", ("*", difference, m), coefficient)
    sixth = sum((limit + offset)**6 for offset in range(16))

    # For s = i+j, summing s+2k+1 over k < s yields 2s^2.
    # Summing over j <= i then gives i(i+1)(14i+1)/3.
    first = limit * (limit - 1) // 2
    second = limit * (limit - 1) * (2 * limit - 1) // 6
    chain = (14 * first**2 + 15 * second + first) // 3

    # Interchanging (i,k) with (j,l) preserves the domain and negates the term.
    shift = ("+", m, 1)
    skew = ("*", ("-", ("*", i, l), ("*", j, k)), ("*", shift, ("*", shift, shift)))

    lengths = (limit - 3, limit - 2, limit - 1, limit)
    slopes = (8, 6, 4, 1)
    box = tuple((n,) + (0,) * index for index, n in enumerate(lengths))
    weighted = ("*", ("*", ("*", i, j), ("*", k, l)), ("+", ("*", 2, m), 1))

    # The two large contributions leave -S^2 at each prefix.
    span = ("+", ("*", 2, i), ("*", 5, j))
    cancellation = ("+", ("*", -1000000, odd), ("*", 999999, span))
    return (
        ("corner-square", ((p,), (q, 0), (0, 8, 3)), odd, rectangle),
        ("binary-sixth", ((2,), (2, 0), (2, 0, 0), (2, 0, 0, 0),
                          (limit, 8, 4, 2, 1)), difference, sixth),
        ("triangular-chain", ((limit,), (1, 1), (0, 1, 1), (1, 1, 1, 2)), 1, chain),
        ("paired-branches", ((2,), (2, 0), (1, 2, 1), (1, 1, 2, 0),
                             (limit, 4, 4, 3, 3)), skew, 0),
        ("weighted-box", box + ((2,) + slopes,), weighted, _weighted_square(lengths, slopes)),
        ("empty-interior", ((1,), (1, 8), (0, 8, 7), (2, 6, 5, 4),
                            (0, 1, 2, 3, 4)), ("-", m, 1000000), 0),
        ("signed-residue", ((3,), (2, 1), (0, 2, 5)), cancellation, -876),
        ("last-point", ((2,), (2, 0), (0, 3, 5)), _needle(k), -5040 * 10**114),
    )
