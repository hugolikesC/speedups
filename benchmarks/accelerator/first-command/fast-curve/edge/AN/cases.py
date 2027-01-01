"""Corrections at the final included index of a long invoice."""

import json


def _request(n, expr, pretty=False):
    if pretty:
        return (json.dumps([n, expr], indent=2) + "\n").encode("ascii")
    return json.dumps([n, expr], separators=(",", ":")).encode("ascii")


def cases():
    limit = 10**15
    last = limit - 1

    # The square vanishes only at the final index. Replace its seven
    # units by the largest allowed negative literal.
    refund = ["if", "==", 1, -2*last, last*last, -1000000, 7]
    first = ("refund", _request(limit, refund), 7*last - 1000000)

    # The roots are n-1 and n. Only the first replaces x by x to the eighth.
    n = limit - 1
    k = n - 1
    square = ["*", "x", "x"]
    fourth = ["*", square, square]
    outside = ["if", "!=", 1, -k-n, k*n, "x", ["*", fourth, fourth]]
    second = ("outside", _request(n, outside, True), k*(k-1)//2 + k**8)

    # (limit+1)*last is limit squared minus one. The two comparisons
    # therefore see zero and minus one respectively on the final item.
    inner = ["if", "<", 0, limit+1, -limit**2, -11, 23]
    precise = ["if", "<", 0, limit+1, 1-limit**2, 11, inner]
    third = ("precision", _request(limit, precise), 11*last - 11)

    # The first factor changes for the final pair, the second only at
    # the last index. The three contributions are -6 per item, 15 and 5(k+10).
    n = limit - 17
    k = n - 1
    pair = ["if", "<=", 1, 1-2*k, k*(k-1), 5, -2]
    final = ["if", ">=", 0, 1, -k, ["+", "x", 10], 3]
    fourth_case = ("overlap", _request(n, ["*", pair, final], True),
                   -6*(n-2) + 15 + 5*(k+10))

    # The constant in the square is legal. Only the length exceeds its cap.
    long_run = ["if", "==", 1, -2*limit, limit**2, -1, 1]
    # The last item alone would qualify, but the constant exceeds its cap by one.
    excess = ["if", "<=", 0, -limit-2, limit**2+1, -2, 11]
    return (first, second, third, fourth_case,
            ("length", _request(limit+1, long_run), None),
            ("coefficient", _request(limit, excess), None))
