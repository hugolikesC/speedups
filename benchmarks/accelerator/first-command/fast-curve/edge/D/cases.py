"""Negative coefficient limits in unreachable conditional expressions."""

import json


def _case(label, n, expr, answer):
    return label, json.dumps([n, expr], separators=(",", ":")).encode("ascii"), answer


def cases():
    low = -(10**30)

    def quadratic(a):
        hidden = ["if", "<=", a, 0, 1, -11, 49]
        return ["if", "<", 0, 1, 0, hidden, ["-", ["*", "x", "x"], 7]]

    def empty(c):
        hidden = ["if", "<", 0, 0, c, 12, 13]
        return ["if", "!=", 0, 1, 0, ["*", 2, "x"], hidden]

    linear = ["if", "<", 0, 1, -7, ["*", -3, "x"],
              ["if", "==", 0, low, -low, 20, 1]]
    hidden = ["if", "<", low, low, low, 97, -97]
    nested = ["if", ">", 0, -low, low + 1, ["+", "x", 2],
              ["if", "==", 0, 1, 0, -9, hidden]]

    return (
        # No index is negative. The six squares sum to 55, less six sevens.
        _case("quadratic", 6, quadratic(low), 55 - 6 * 7),
        # All seven indices are below seven, giving -3 times their sum.
        _case("linear", 7, linear, -3 * 21),
        # The outer test is positive by one at x = 1. Only zero takes
        # the inner test, where it gives -9 and skips all three lower bounds.
        _case("nested", 5, nested, -9 + 3 + 4 + 5 + 6),
        # An empty sum is zero even though both branches require validation.
        _case("empty", 0, empty(low), 0),
        # Each changes just one inactive coefficient by one from a valid case.
        _case("quadraticbelow", 6, quadratic(low - 1), None),
        _case("emptybelow", 0, empty(low - 1), None),
    )
