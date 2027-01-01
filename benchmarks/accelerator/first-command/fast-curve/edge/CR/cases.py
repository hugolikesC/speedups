"""Adjacent branch windows with isolated roots and empty intersections."""

import json


def _request(n, cut, left, right):
    formula = ["if", "<", 0, 1, -cut, left, right]
    return json.dumps([n, formula], separators=(",", ":")).encode("ascii")


def cases():
    limit = 10**15
    # Neither branch has an index. Both still contain valid expressions,
    # including the negative coefficient at exactly the allowed magnitude.
    left = ["if", "!=", 1, -2*(limit-1), (limit-1)**2, 1000000, -1000000]
    right = ["if", "!=", -1, 2*limit, -limit**2, -1000000, 1000000]
    empty = _request(0, limit, left, right)

    # Each excluded point lies in the opposite half. The sums are
    # 1+2+3+4 and -(4+5+6+7+8), with no exception payments.
    before = ["if", "!=", 1, -8, 16, ["+", "x", 1], -17]
    after = ["if", "!=", 1, -6, 9, ["-", 0, "x"], 29]
    outside = _request(9, 4, before, after)

    # (x-4)(x-5) is never negative on integers. Each half sees one
    # zero. The left pays 2*(0+1+2+3)-1 and the right 3*(6+...+10)-2.
    test = ["if", "!=", 1, -9, 20]
    a = test + [["if", "<", 1, -9, 20, 71, ["*", 2, "x"]], -1]
    b = test + [["if", "<", 1, -9, 20, 83, ["*", 3, "x"]], -2]
    gap = _request(11, 5, a, b)

    # Only the last two positions pay. The right branch has just one
    # index, so its exclusion covers it completely. The difference
    # (limit-2)^2 - (limit-1)^2 simplifies to 3 - 2*limit.
    k = limit - 1
    square = ["*", "x", "x"]
    positive = ["if", "!=", 1, -2*(k-1), (k-1)**2, 0, square]
    negative = ["if", "!=", -1, 2*k, -k*k, 0, ["-", 0, square]]
    adjacent = _request(limit, k, positive, negative)

    # Each malformed formula differs from one above by exactly one edit.
    # The empty request exceeds the coefficient magnitude limit by one.
    too_large = right.copy()
    too_large[4] -= 1
    overflow = _request(0, limit, left, too_large)
    # The last conditional lacks its required, unreachable false branch.
    incomplete = _request(9, 4, before, after[:-1])

    return (
        ("empty", empty, 0),
        ("outside", outside, -20),
        ("gap", gap, 129),
        ("adjacent", adjacent, 3 - 2*limit),
        ("overflow", overflow, None),
        ("incomplete", incomplete, None),
    )
