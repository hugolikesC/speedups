"""Products whose factors change at a common threshold."""

import json


def _request(n, left, right):
    return json.dumps([n, ["*", left, right]], separators=(",", ":")).encode("ascii")


def cases():
    # At 3 both inclusive tests pass. The three groups give
    # 3*(2+3+4) + 5*6 - 2*(5+4+3) = 33.
    shared = _request(7, ["if", "<=", 0, 1, -3, ["+", "x", 2], -2],
                         ["if", ">=", 0, 1, -3, ["-", 9, "x"], 3])

    # Both thresholds lie at 5/2. No integer tie occurs.
    # The first three products sum to 2+6+12. The rest give -6*(3+4+5).
    half = _request(6, ["if", "<", 0, 2, -5, ["+", "x", 1], ["*", 2, "x"]],
                       ["if", ">=", 4, 0, -25, -3, ["+", "x", 2]])

    # Opposite quadratics share roots 2 and 8. The five outside products
    # give -10, the roots give 2-4, and the interior gives -9+0+25+72+147.
    square = ["*", "x", "x"]
    twins = _request(12, ["if", "<", 1, -10, 16, square, -1],
                         ["if", ">=", -1, 10, -16, ["-", "x", 4], 2])

    # (2x-n)^2 vanishes at exactly one index. Every other product is -6.
    n = 10**15
    fourth = ["*", square, square]
    left = ["if", "==", 4, -4*n, n*n, fourth, -3]
    right = ["if", "!=", 0, -2, n, 2, ["-", 1, fourth]]
    q = (n // 2)**4
    isolated = _request(n, left, right)

    # Raise only the constant coefficient from the inclusive cap by one.
    excess = _request(n, ["if", "==", 4, -4*n, n*n+1, fourth, -3], right)

    # The active powers never coincide, but the declared degrees add to nine.
    degree = _request(7, ["if", "<", 0, 1, -3, fourth, 1],
                         ["if", ">=", 0, 1, -3, ["*", fourth, "x"], 2])

    return (
        ("shared", shared, 33),
        ("half", b"\t " + half + b"\r\n", -52),
        ("twins", twins, 223),
        ("isolated", isolated, q * (1-q) - 6 * (n-1)),
        ("excess", excess, None),
        ("degree", degree, None),
    )
