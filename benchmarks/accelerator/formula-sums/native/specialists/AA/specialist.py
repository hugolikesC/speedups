"""Compute the festival's cleaning bill in cents without visiting each night.

For positive opening dimensions r and c, the area grows every day. Day x
qualifies for hand washing when (2*x + r + c)**2 <= 4*capacity + (r-c)**2.
The integer square root keeps a day exactly at capacity in the hand rate.

The calculation assumes one new row and column per day, a nonnegative
capacity and a fixed hire fee on every night above capacity.
"""

from math import isqrt


def _panels(days, area, span):
    # Sum area + span*x + x*x for x from zero through days - 1.
    return days * area + days * (days - 1) * (3 * span + 2 * days - 1) // 6


def total(params) -> int:
    n = params["n"]
    rows, cols = params["rows"], params["cols"]
    span = rows + cols
    area = rows * cols
    bound = isqrt(4 * params["capacity"] + (rows - cols) ** 2)
    hand_days = min(n, max(0, (bound - span) // 2 + 1))

    # Price all panels at the scrubber rate and adjust the opening nights.
    scrub = params["scrub"]
    return (
        scrub * _panels(n, area, span)
        + (params["hand"] - scrub) * _panels(hand_days, area, span)
        + params["hire"] * (n - hand_days)
    )
