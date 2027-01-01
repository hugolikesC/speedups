"""Negative quadratic terms at the signed 64-bit product boundary."""

import json


def cases():
    m = 2**63

    def packet(test, a, b, c, yes, no):
        return json.dumps([3, ["if", test, a, b, c, yes, no]]).encode("ascii")

    # At x=2 the leading term equals -2^63. Only zero avoids the charge.
    exact = packet("<", -(m // 4), 0, 0, -11, 7)

    # At x=2 the term is four units below -2^63. Both positive
    # indices still take the negative branch, even without a constant.
    below = packet(">=", -(m // 4) - 1, 0, 0, 3, -5)

    # The polynomial factors as (1-x)(m*x+1), so only x=1 matches.
    root = packet("==", -m, m - 1, 1, 40, -2)

    # The constant m leaves -1 at x=1. Both positive indices select
    # -m*x-1, with -m built entirely from legal factors.
    negative = ["*", ["*", -32768, 65536], ["*", 65536, 65536]]
    wide = packet("<", -m - 1, 0, m, ["-", ["*", negative, "x"], 1], 7)

    # One coefficient exceeds its permitted magnitude by one.
    coefficient = packet("<", -(10**30 + 1), 0, 0, -11, 7)

    # The coefficient is legal but the negative charge is one too large.
    charge = packet("<", -(m // 4), 0, 0, -1000001, 7)

    return (("exact", exact, 7 - 2 * 11), ("below", below, 3 - 2 * 5),
            ("root", root, 40 - 2 * 2), ("wide", wide, 5 - 3 * m),
            ("coefficient", coefficient, None), ("charge", charge, None))
