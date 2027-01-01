"""Products with wide integer intermediates and bounded expression trees."""

import json


def _product(factors):
    if len(factors) == 1:
        return factors[0]
    mid = len(factors) // 2
    return ("*", _product(factors[:mid]), _product(factors[mid:]))


def _data(n, expr):
    return json.dumps((n, expr), separators=(",", ":")).encode("ascii")


def cases():
    # All 48 factors have magnitude 10^6. One negative makes the product -10^288.
    factors = [-1_000_000] + [1_000_000] * 47
    full = _product(factors)

    # Depth 24. The 23 factors of -2^19 multiply indices summing to six.
    chain = "x"
    for _ in range(23):
        chain = ("*", chain, -524_288)

    # (m-1)(m+1) - m*m leaves exactly -1 at each of thirteen indices.
    m = _product([999_983] * 11)
    cancel = ("-", ("*", ("-", m, 1), ("+", m, 1)), ("*", m, m))

    # Only 1 and 3 contribute eighth powers. Three other indices give -1.
    gate = ("if", "==", 1, -4, 3, _product(["x"] * 8), -1)
    gated = ("*", _product([1_000_000] * 20), gate)

    # A 49th factor gives the balanced product 97 nodes.
    # Extending the chain by one factor gives depth 25 with 49 nodes.
    return (
        ("balanced", _data(3, full), -3 * 10**288),
        ("chain", _data(4, chain), -(6 << 437)),
        ("cancel", _data(13, cancel), -13),
        ("gated", _data(5, gated), 6559 * 10**120),
        ("nodes", _data(3, _product(factors + [2])), None),
        ("depth", _data(4, ("*", chain, 2)), None),
    )
