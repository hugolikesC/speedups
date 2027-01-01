"""Balanced formulas with 48 leaves and 47 internal operations."""

import json


def _join(op, terms):
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    return op, _join(op, terms[:mid]), _join(op, terms[mid:])


def _tiers(lo, hi):
    if hi == lo + 1:
        return lo - 24
    mid = (lo + hi) // 2
    scale = 10**28
    return ("if", "<", 0, scale, -mid * scale,
            _tiers(lo, mid), _tiers(mid, hi))


def _factor(weight):
    # Six leaves give weight*x + 1 after the large constants cancel.
    return ("+", ("+", 1000000, ("*", "x", weight)),
            ("+", 1, ("+", -500000, -500000)))


def _request(n, expr):
    return json.dumps([n, expr], separators=(",", ":")).encode("ascii")


def cases():
    n = 10**15
    # Forty-eight copies of x sum to 48 times the triangular number.
    ramp = _join("+", ["x"] * 48)

    # Each three-unit fee includes a unit replaced by -(i+1) at a double root.
    # Across the final 16 indices the reduction is 2 + ... + 17 = 152.
    rebates = _join("+", [
        ("+", 2, ("if", "==", 1, -2*r, r*r, -i-1, 1))
        for i, r in enumerate(range(n - 1, n - 17, -1))
    ])

    # The valid product sums 1^8 + 2^8 + 3^8. One changed leaf raises
    # the last factor to degree two without increasing the node count.
    factors = [_factor(1) for _ in range(8)]
    eighth = _join("*", factors)
    ninth = _join("*", factors[:-1] + [_factor("x")])

    # Binary search selects x-24 for each x in 0..47, totaling -24.
    # Expanding to 49 leaves gives 97 nodes even with no rows to visit.
    return (
        ("ramp", _request(n, ramp), 24*n*(n-1)),
        ("tiers", b"\t" + _request(48, _tiers(0, 48)) + b"\r\n", -24),
        ("eighth", _request(3, eighth), 6818),
        ("rebates", _request(n, rebates), 48*n - 152),
        ("overfull", _request(0, _tiers(0, 49)), None),
        ("ninth", _request(3, ninth), None),
    )
