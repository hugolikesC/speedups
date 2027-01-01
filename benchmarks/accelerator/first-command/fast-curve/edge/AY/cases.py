"""Exact eighth-degree expressions with alternating branch choices."""

import json


def _packet(n, expr):
    return json.dumps((n, expr), separators=(",", ":")).encode("ascii")


def _square(expr):
    return ("*", expr, expr)


def _eighth_sum(m):
    # Sum of eighth powers from 1 to m. This polynomial vanishes at 0
    # and its difference between m and m - 1 is m**8.
    u = m * (m + 1)
    return u * (2 * m + 1) * (5 * u**3 - 10 * u**2 + 9 * u - 3) // 90


def cases():
    x = "x"
    shifted = ("+", x, 1)
    x4 = _square(_square(x))
    shifted4 = _square(_square(shifted))
    x8 = _square(x4)
    shifted8 = _square(shifted4)
    odd = ("if", "==", 1, -4, 3)  # (x - 1)(x - 3) vanishes at 1 and 3.

    # Over 0 through 4 the bases are 1, 1, 3, 3, 5.
    toggle = (*odd, x8, shifted8)
    toggle_total = 2 + 2 * 3**8 + 5**8

    # The left test picks 2 and 4. The products are zero, opposite
    # pairs of 2**8 and 4**8, then the negative of 6**4 times 5**4.
    first = ("if", "==", 1, -6, 8, x4, shifted4)
    second = (*odd, shifted4, ("-", 0, x4))
    cross = ("*", first, second)
    cross_total = -(30**4)

    # JSON repeats the 11-node conditional eight times under seven
    # products, reaching exactly 95 nodes. Bases are 3, 2, 9, -2, 15.
    linear = (*odd, ("*", -2, ("-", x, 2)), ("*", 3, shifted))
    full = _square(_square(_square(linear)))
    full_total = 3**8 + 2 * 2**8 + 9**8 + 15**8

    # Starting from (x + 1)**8 everywhere, switching to -x**8 at
    # n - 4 and n - 2 removes the four powers from n - 4 through n - 1.
    n = 10**15
    centre = n - 3
    distant = ("if", "==", 1, -2 * centre, centre**2 - 1, ("-", 0, x8), shifted8)
    distant_total = _eighth_sum(n - 5) + n**8

    # The two tests agree, so the chosen degrees are 4 + 4 or 3 + 5.
    # The structural degree is max(4, 3) + max(4, 5) = 9, one too high.
    left = (*odd, x4, ("*", x, ("*", x, x)))
    right = (*odd, x4, ("*", x4, x))
    split = ("*", left, right)

    # Adding a literal raises only the node count past its limit, to 97.
    extra = ("+", full, 1)
    return (
        ("toggle", _packet(5, toggle), toggle_total),
        ("cross", _packet(6, cross), cross_total),
        ("capacity", _packet(5, full), full_total),
        ("distant", _packet(n, distant), distant_total),
        ("splitdegree", _packet(5, split), None),
        ("extra", _packet(5, extra), None),
    )
