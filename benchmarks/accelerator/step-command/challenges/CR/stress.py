"""Exact controls for simultaneous affine counter updates."""

from math import comb


def cases():
    horizon = 10**15

    # The second pair of steps would invert the first pair.
    interrupted = (
        "interrupted",
        (12, -7, 19),
        (
            ((1, 1, 0, 5), (0, 1, 0, 0), (-1, 0, 1, 0)),
            ((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0)),
            ((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0)),
            ((1, -1, 0, -5), (0, 1, 0, 0), (1, -1, 1, -5)),
        ),
        2,
        (-7, 7, 10),
    )

    # Each full pair sends (x,y,z,w) to (x+2,y+2,z-3,y).
    reset = (
        "reset",
        (4, -3, 14, 1_000_000),
        (
            ((0, 1, 0, 0, 0), (1, 0, 0, 0, 3), (1, 0, 1, 0, 0), (0, 0, 0, 0, 0)),
            ((0, 1, 0, 0, -1), (1, 0, 0, 0, 2), (0, -1, 1, 0, 0), (1, 0, 0, 1, 0)),
        ),
        5,
        (1, 11, 16, 0),
    )

    # The second field starts at -1 and collects 1..t plus one on odd ticks.
    ceiling = (
        "ceiling",
        (1, -1),
        (((1, 0, 1), (1, 1, 1)), ((1, 0, 1), (1, 1, 0))),
        2**32 - 1,
        (2**32, 2**63 - 1),
    )

    # Although the matrix is dense, y-x increases by four at each step.
    floor = (
        "floor",
        (0, 2),
        (((2, -1, 0), (1, 0, 4)),),
        2**31,
        (-(2**63), -(2**63) + 2**33 + 2),
    )

    # Interleave two halves of a Pascal recurrence by placing even levels first.
    levels = (2, 4, 6, 8, 10, 12, 14, 16, 1, 3, 5, 7, 9, 11, 13, 15)
    pascal = tuple(
        tuple(int(j == k or j == k - 1) for j in levels) + (int(k == 1),)
        for k in levels
    )
    folded = (
        "folded",
        tuple(comb(16, k) for k in levels),
        (pascal,),
        horizon,
        tuple(comb(horizon + 16, k) for k in levels),
    )

    # A full period adds two to x, adds the new x to y and subtracts
    # three times the old y from z. Only the first rotation remains.
    q = horizon // 3
    x = -3 + 2*q
    y = 8 - q + 2*comb(q, 2)
    z = 11 - 3*(8*q - comb(q, 2) + 2*comb(q, 3))
    rotating = (
        "rotating",
        (-3, 8, 11),
        (
            ((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 2)),
            ((1, 0, 1, 0), (-3, 1, 0, 0), (0, 0, 1, 0)),
            ((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0)),
        ),
        horizon,
        (y, z, x + 2),
    )

    # In logical order the centered counters start at (4,-1,7,6).
    # The odd horizon contributes a minus sign to the binomial expansion.
    t = horizon - 1
    second = comb(t, 2)
    third = comb(t, 3)
    alternating = (
        "alternating",
        (6, 12, -4, -1),
        (((-1, 0, 0, 0, 4), (0, -1, 1, 0, 13),
          (1, 0, -1, 0, -8), (0, 1, 0, -1, -19)),),
        t,
        (2 - 4, 5 - (7 + t + 4*second), -3 - (-1 - 4*t),
         -7 - (6 - 7*t - second - 4*third)),
    )

    # Paired offsets cancel except for two net gains of 100000 and 47573.
    offsets = (
        1_000_000, -1_000_000, -1_000_000, 1_000_000,
        200, -300, -300, 200, 17, 17, -42, -42,
        -400_000, -300_000, 100_000, 147_573,
    )
    gain = 147_573 * (horizon // 16)
    transfers = (
        "transfers",
        (31, -47),
        tuple(((0, 1, amount), (1, 0, -amount)) for amount in offsets),
        horizon,
        (31 + gain, -47 - gain),
    )
    return interrupted, reset, ceiling, floor, folded, rotating, alternating, transfers
