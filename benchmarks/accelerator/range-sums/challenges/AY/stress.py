"""Exact nested sums where coordinates matter even without a direct read."""

from math import comb, factorial


def _fifth(value):
    square = ("*", value, value)
    return ("*", ("*", square, square), value)


def cases():
    x, y, z, u, v = (("var", i) for i in range(5))

    # Each choice of five distinct indices has one descending ordering.
    n = 10**15
    descent = (
        "five-hidden",
        ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1)),
        -7,
        -7 * comb(n, 5),
    )

    # The unused lengths x+1 and x+2 extend a falling factorial of
    # order seven to order nine. Summing chooses a tenth position.
    n = 10**12 + 37
    falling = x
    for shift in range(1, 7):
        falling = ("*", falling, ("-", x, shift))
    widths = (
        "two-widths",
        ((n,), (1, 1), (2, 1, 0)),
        falling,
        factorial(9) * comb(n + 2, 10),
    )

    # For fixed x, put t = y+1. The two equal widths contribute
    # t*t*(t-x) after summing z and u. Summing over t gives (x^2-x^4)/12.
    n = 10**14 + 101
    shared = (
        "shared-width",
        ((n,), (0, 1), (1, 0, 1), (1, 0, 1, 0)),
        ("+", ("-", ("*", 2, z), x), 1),
        -((n - 2) * (n - 1) * n * (n + 1) * (2 * n - 1) // 120),
    )

    # Swapping y and z preserves both later ranges and reverses the sign.
    n = 10**15 - 19
    mirror = (
        "mirror-tail",
        ((n,), (0, 1), (0, 1, 0), (0, 0, 1, 1), (1, 0, 0, 0, 1)),
        ("*", ("-", y, z), ("+", v, 1)),
        0,
    )

    # The first outer branch is empty. For each remaining y, the sum
    # of u over u < z < n+y counts triples chosen from n+y positions.
    n = 10**15
    interior = (
        "interior-scale",
        ((3,), (0, 8), (n, 0, 1), (0, 0, 0, 1)),
        u,
        comb(n + 8, 4) + comb(n + 16, 4) - 2 * comb(n, 4),
    )

    # The two y weights sum to -1. For each x, there are C(n+1,2)
    # pairs u <= z, and their u values sum to C(n+1,3).
    n = 10**13 + 17
    joined = (
        "distant-fan-in",
        ((n,), (2, 0), (n, 0, 0), (1, 0, 0, 1), (0, 8, 0, 0, 1)),
        ("-", ("*", 3, y), 2),
        -(8 * comb(n, 2) * comb(n + 1, 2) + n * comb(n + 1, 3)),
    )

    # Although x varies, the last range reads only y, which is always zero.
    empty = (
        "fixed-zero-gate",
        ((7,), (1, 0), (0, 0, 8)),
        ("+", 1000000, z),
        0,
    )

    # The fifth powers cancel. For z < a and u < b, summing 2*v-z
    # over v < z+u leaves z*(u-1) + u*(u-1).
    correction = ("-", _fifth(("+", y, u)), _fifth(("+", u, y)))
    total = 0
    for i in range(3):
        for j in range(i + 1):
            a, b = 2 * i + j, 2 + j
            total += comb(a, 2) * (comb(b, 2) - b) + 2 * a * comb(b, 3)
    cancellation = (
        "cancelled-reads",
        ((3,), (1, 1), (0, 2, 1), (2, 0, 1, 0), (0, 0, 0, 1, 1)),
        ("+", correction, ("-", ("*", 2, v), z)),
        total,
    )

    return descent, widths, shared, mirror, interior, joined, empty, cancellation
