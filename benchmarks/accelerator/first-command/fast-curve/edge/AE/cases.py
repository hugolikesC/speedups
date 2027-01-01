"""Depth counts expression nodes, starting at one for the formula root."""

import json


def _request(n, expr):
    return json.dumps((n, expr), separators=(",", ":")).encode("ascii")


def cases():
    # Each chain has 23 operations above a leaf. The JSON envelope adds none.
    left = right = "x"
    for fee in range(1, 24):
        left = ("+", left, fee)
        right = ("-", fee, right)

    # Each equality selects its own index. Charges -11 through 11 cancel,
    # leaving only the final fallback at index 23.
    bands = 41
    for i in range(22, -1, -1):
        bands = ("if", "==", 1, -2*i, i*i, i-11, bands)

    # A balanced eighth power has 15 nodes at depth four. The two arms
    # grow to 53 and 41 nodes. The conditional gives 95 nodes at depth 24.
    power = flat = "x"
    for _ in range(3):
        power = ("*", power, power)
    for _ in range(19):
        power = ("+", power, 1)
    for _ in range(20):
        flat = ("+", 1, flat)
    combined = ("if", "==", 1, -4, 4, power, flat)

    return (
        # The left chain adds 1 through 23 to each index.
        ("left", _request(4, left), 4*276 + 6),
        # Every two subtractions add one, leaving 23 - (x + 11).
        ("right", _request(6, right), 6*12 - 15),
        ("bands", _request(24, bands), 41),
        # Only index two gets the special charge of 2**8 + 19.
        ("combined", _request(4, combined), 20 + 21 + 275 + 23),
        # One extra level fails even when the entire request is empty.
        ("extra", _request(4, ("+", left, 24)), None),
        ("empty", _request(0, ("if", "<", 0, 1, 0, bands, 0)), None),
    )
