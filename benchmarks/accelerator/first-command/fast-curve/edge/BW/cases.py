"""Integer comparisons around the first square above 2**53."""

import json
from math import isqrt


def _request(n, formula):
    return json.dumps([n, formula], separators=(",", ":")).encode("ascii")


def cases():
    m = isqrt(2**53) + 1
    s = m*m

    # x² <= s-1 charges 5 for 0 through m-1, then -3 at m.
    below = ["if", "<=", 1, 0, 1-s, 5, -3]

    # s+1 > x² includes m. The selected indices sum to a triangular number.
    above = ["if", ">", -1, 0, s+1, "x", -11]

    # (x-m)² = 1 selects exactly m-1 and m+1, whose sum is 2m.
    neighbors = ["if", "==", 1, -2*m, s-1, "x", 0]

    # At x=1 the two tests see -1 and +1. At 0 and 2 the left
    # charge vanishes. Rounding either varying coefficient loses the match.
    paired = ["*", ["if", "<", s-1, -s, 0, -5, 0],
                   ["if", ">", -s, s+1, 0, 17, 3]]

    # The unreachable leaf exceeds the magnitude limit by one.
    leaf = ["if", "==", 1, 0, -s-1, -1000001, 0]

    return (
        ("below", _request(m+1, below), 5*m-3),
        ("above", _request(m+1, above), m*(m+1)//2),
        ("neighbors", _request(m+2, neighbors), 2*m),
        ("paired", _request(3, paired), -85),
        ("leaf", _request(m+1, leaf), None),
        # This otherwise valid formula has one index too many.
        ("length", _request(10**15+1, below), None),
    )
