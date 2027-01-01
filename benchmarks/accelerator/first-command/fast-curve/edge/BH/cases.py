"""Constant predicates with different active and declared degrees."""

import json


def _request(n, expr):
    return json.dumps((n, expr), separators=(",", ":")).encode("ascii")


def cases():
    limit = 10**30
    t = ("-", "x", 5)
    square = ("*", t, t)
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)

    # Zero equals zero. Every term is minus one million, even at huge indices.
    flat = ("if", "==", 0, 0, 0, -1000000, eighth)

    # Zero is never unequal to itself. The offsets -5 through 5 give two
    # copies of each positive eighth power from 1 through 5 and one zero.
    peak = ("if", "!=", 0, 0, 0, 17, eighth)
    paired = 2 * (1 + 256 + 6561 + 65536 + 390625)

    # Each factor declares degree four. The product selects 3*(2-x),
    # whose sum is three times 2n minus the triangular sum, all in integers.
    n = 10**9 + 1
    crossed = ("*", ("if", "<", 0, 0, -limit, ("-", 2, "x"), fourth),
               ("if", "<=", 0, 0, limit, fourth, 3))

    # The outer test passes and the inner one fails. Summing x cubed
    # from 0 through 20 gives the square of the twentieth triangular number.
    cube = ("*", "x", ("*", "x", "x"))
    nested = ("if", ">", 0, 0, limit, ("if", ">=", 0, 0, -1, eighth, cube), "x")

    # Only the root exceeds degree eight. Both arms contribute to validation.
    ninth = ("*", "x", ("if", "==", 0, 0, 0, 5, eighth))
    # A single dormant coefficient exceeds the magnitude limit by one.
    dormant = ("if", "!=", 0, 0, 0, ("if", "<", 0, 0, -limit-1, fourth, "x"), 7)

    return (
        ("flat", _request(10**15, flat), -(10**21)),
        ("peak", _request(11, peak), paired),
        ("crossed", _request(n, crossed), 3 * n * (5 - n) // 2),
        ("nested", _request(21, nested), 210**2),
        ("ninth", _request(8, ninth), None),
        ("dormant", _request(0, dormant), None),
    )
