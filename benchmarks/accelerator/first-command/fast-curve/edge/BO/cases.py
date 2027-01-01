"""Descending linear tests at the first two integer positions."""

import json


def cases():
    def request(n, expr):
        return json.dumps([n, expr], separators=(",", ":")).encode("ascii")

    limit = 10**30
    n = 10**15

    # The strict test fails at signed zero. Then 8+7+6+5+4 offsets -7.
    origin = b' \t[6,\r\n ["if","<",0,-3,-0,["-",9,"x"],-7]]\n'

    # The line already starts below zero and never returns. Sum 5-x.
    below = request(n, ["if", "!=", 0, -limit, -1, ["-", 5, "x"], 1000000])

    # Crossings at 1 and 1/2 give products 14, -77, then eleven copies of 33.
    early = ["if", ">=", 0, -1, 1, 7, -3]
    late = ["if", "<=", 0, -2, 1, -11, 2]
    overlap = request(13, ["*", early, late])

    # The outer tie pays 5. The second line is still positive by exactly
    # one at x=1, paying -37 there and 8 at the remaining 47 positions.
    second = ["if", ">", 0, 1-limit, limit, -37, 8]
    precision = request(49, ["if", "==", 0, -1, 0, 5, second])

    # One excess unit of slope magnitude, then one missing alternative.
    steep = request(3, ["if", "<", 0, -limit-1, 1, 8, 4])
    missing = request(1, ["if", ">=", 0, -1, 0, 8])
    return (
        ("origin", origin, 23),
        ("below", below, 5*n - n*(n-1)//2),
        ("overlap", overlap, 300),
        ("precision", precision, 344),
        ("steep", steep, None),
        ("missing", missing, None),
    )
