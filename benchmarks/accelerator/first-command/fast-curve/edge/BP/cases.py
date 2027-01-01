"""Quadratics strictly positive at every integer index."""

import json


def cases():
    def request(n, *fields):
        return json.dumps([n, ["if", *fields]]).encode("ascii")

    # k*(x-1)^2 + 1 stays positive even at x = 1. Sum x-4 over eight terms.
    k = 5 * 10**29
    minimum = request(8, "==", k, -2*k, k+1, 1_000_000, ["-", "x", 4])

    # The double root of (2*x-9)^2 falls between indices 4 and 5.
    # All squares from zero through ten contribute, totaling 385.
    tangent = b' [11, ["if", "!=", 4, -36, 81, ["*", "x", "x"], -7]]\n'

    # (3*x-10)*(3*x-11) is nonpositive only between 10/3 and 11/3.
    # No integer qualifies, so nine positions each cost -13.
    sliver = request(9, "<=", 9, -63, 110, 47, -13)

    # The last index minimizes (x-last)^2 + 1. Every x pays 3*x-1.
    n = 10**15
    last = n - 1
    endpoint = request(n, ">", 1, -2*last, last*last+1, ["-", ["*", 3, "x"], 1], 0)

    # One excessive coefficient, then a missing mandatory false arm.
    excess = request(6, ">", 10**30 + 1, 0, 1, 5, 0)
    missing = request(6, ">", 1, -4, 5, 3)
    return (("minimum", minimum, -4), ("tangent", tangent, 385),
            ("sliver", sliver, -117), ("endpoint", endpoint, 3*n*last//2 - n),
            ("excess", excess, None), ("missing", missing, None))
