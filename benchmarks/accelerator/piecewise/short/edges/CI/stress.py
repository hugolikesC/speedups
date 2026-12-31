"""Two-slot cost adjustments in large signed integer units."""


def cases():
    pair = ("*", -1000000, 1000000)
    block = ("*", pair, pair)
    scale = ("*", block, ("*", pair, -1000000))
    return (
        # Charges 2 * 10**42 and -7 * 10**42 exceed signed 128-bit range.
        ("scaled", ("*", scale, ("if", "<", 1, -2, 0, -7, 2)),
         -5_000000_000000_000000_000000_000000_000000_000000),

        # Charges 10**24 + 7 and -10**24 - 6 cancel to one unit.
        ("residual", ("if", "==", 0, 1, 0, ("+", block, 7), ("-", -6, block)), 1),

        # Charges -999996000003 * 10**12 and -999995000000 * 10**12.
        ("odd", ("*", ("*", pair, ("-", -999999, "x")),
                 ("if", ">=", 0, -2, 1, -999997, -999995)),
         -1_999991_000003_000000_000000),
    )
