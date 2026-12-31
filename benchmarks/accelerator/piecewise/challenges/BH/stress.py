"""Degree-eight totals with short intervals and isolated changes of sign."""

from math import prod


def _fourth(value):
    square = ("*", value, value)
    return "*", square, square


def _eighth(value):
    fourth = _fourth(value)
    return "*", fourth, fourth


def cases():
    limit = 10**15
    x = "x"
    following = _eighth(("+", x, 1))
    current = _eighth(x)
    falling = x
    for j in range(1, 8):
        falling = ("*", falling, ("-", x, j))

    singleton = ("if", "==", 0, 0, 0, ("-", 0, _eighth(("-", x, 10**6))), 2)
    ninth = ("if", "<=", 0, 1, -8, falling, -17)

    end = limit - 1
    tip = ("if", ">=", -1, 2 * end, -end * end, following, 0)

    # Only r and r+1 take the inner branch. The large terms cancel.
    r = limit - 3
    signs = ("if", "<", 0, 1, -r - 1, ("-", 0, following), ("+", current, 7))
    adjacent = ("if", "!=", 1, -2 * r - 1, r * (r + 1), 0, signs)

    center = 10**12
    scale = 10**6
    sliver = ("if", "<", scale, -2 * scale * center, scale * center * center - 2,
              ("-", 0, _eighth(("-", x, 1))), 5)

    mid = limit // 2
    triple = ("if", ">", 1, -2 * mid, mid * mid - 2, -1, ("-", following, current))

    # The two quartic factors overlap at k+3, k+4 and k+5.
    k = limit // 3
    power = _fourth(("+", x, 2))
    left = ("if", ">=", -1, 2 * k + 5, -k * (k + 5), power, 0)
    right = ("if", "<", 1, -2 * k - 11, (k + 2) * (k + 9), power, 0)
    y = k + 6
    symmetric = 3 * y**8 + 56 * y**6 + 140 * y**4 + 56 * y**2 + 2

    # Reverse the sign of two falling factorials in an otherwise full sum.
    n = limit - 5
    a, b = n - 5, n - 3
    puncture = ("if", "==", 1, -a - b, a * b, ("-", 0, falling), falling)
    full = prod(range(n - 8, n + 1)) // 9
    flipped = prod(range(a - 7, a + 1)) + prod(range(b - 7, b + 1))

    return (
        ("singleton", 1, singleton, -(10**48)),
        ("ninth", 10, ninth, 40320 - 17),
        ("tip", limit, tip, limit**8),
        ("adjacent", limit - 1, adjacent, 7),
        ("sliver", limit - 2, sliver, 5 * (limit - 3) - (center - 1)**8),
        ("triple", limit - 3, triple, (mid + 2)**8 - (mid - 1)**8 - (limit - 6)),
        ("overlap", limit - 4, ("*", left, right), symmetric),
        ("puncture", n, puncture, full - 2 * flipped),
    )
