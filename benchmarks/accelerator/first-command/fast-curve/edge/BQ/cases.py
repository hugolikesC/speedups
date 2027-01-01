"""Rebates applied only at widely separated order numbers."""

import json


def _request(n, expr):
    return json.dumps((n, expr), separators=(",", ":")).encode("ascii")


def cases():
    # (x-5)(x-359) replaces two ordinary charges of 50 by 17.
    annual = b'\r\n [365,\t["if", "==", 1, -364, 1795, 17, 50]] \n'
    annual_total = 365 * 50 - 2 * 33

    # -(n+1)x(x-n+1) vanishes at both included endpoints.
    # Remove the two ordinary charges and issue two maximum credits.
    n = 10**15
    ends = ("if", "!=", -n - 1, n*n - 1, 0, ("+", "x", 7), -1000000)
    ends_total = n*(n-1)//2 + 7*n - (7 + n-1 + 7) - 2000000

    # -10(x-left)(x-right) reaches the negative coefficient limit.
    # Waive the square portion of each qualifying charge, keeping the fee.
    left, right = 2 * 10**14, 5 * 10**14
    b = 10 * (left + right)
    c = -10 * left * right
    square = ("*", "x", "x")
    fees = ("+", 25, ("if", "==", -10, b, c, 0, square))
    fees_total = 25*n + n*(n-1)*(2*n-1)//6 - left**2 - right**2

    # The second root is the excluded upper endpoint. Only order 17
    # receives the discount of 16 per unit on its 18 units.
    stop = n - 17
    rate = ("if", "==", 1, -n, 17 * stop, -5, 11)
    units = ("*", ("+", "x", 1), rate)
    units_total = 11 * stop * (stop+1) // 2 - 16 * 18

    # One coefficient exceeds its limit by one. The other near miss
    # omits only the ordinary rate after an otherwise valid rebate.
    below = ("+", 25, ("if", "==", -10, b, c - 1, 0, square))
    return (
        ("annual", annual, annual_total),
        ("bookends", _request(n, ends), ends_total),
        ("waiver", _request(n, fees), fees_total),
        ("cutoff", _request(stop, units), units_total),
        ("excess", _request(n, below), None),
        ("missing", _request(stop, ("*", ("+", "x", 1), rate[:-1])), None),
    )
