"""Signed high-degree charges near and beyond machine integer limits."""


def _eighth(t):
    square = ("*", t, t)
    fourth = ("*", square, square)
    return ("*", fourth, fourth)


def cases():
    unit = ("*", 65_536, 65_536)
    minimum = ("*", ("*", -32_768, 65_536), unit)
    power = _eighth("x")

    # At index one a reversal negates the minimum signed 64-bit charge.
    # The following nine indices still use the full eighth-degree rate.
    reverse = ("if", "==", 1, -2, 1, -1, 1)
    reversal = ("*", ("*", minimum, power), reverse)

    # Opposite sides of a centred tolerance sweep cancel. At both ends
    # the eighth power equals 2**128 before adding the fixed fee.
    distance = ("-", "x", 65_536)
    rate = ("if", "<", 0, 1, -65_536, -1_000_000, 1_000_000)
    tolerance = ("*", rate, ("+", _eighth(distance), 1))

    # Two adjacent corrected orders carry a negative coefficient just
    # below -2**63. Scaling the quantity also enlarges every power term.
    k = 10**12
    amount = ("-", ("*", 1_000_000, "x"), 1)
    refund = ("*", ("-", minimum, 1), _eighth(amount))
    orders = ("if", "==", 1, -2*k-1, k*(k+1), refund, 3)

    # The parallel ledgers cancel down to -x**8 until the final
    # settlement reverses the positive entry at an exact double root.
    last = 10**15 - 1
    wide = ("*", unit, unit)
    scale = ("*", wide, wide)
    debit = ("*", ("-", -1, scale), power)
    sign = ("if", "==", 1, -2*last, last*last, -1, 1)
    ledgers = ("+", debit, ("*", sign, ("*", scale, power)))

    return (
        ("reversal", 11, reversal),
        ("tolerance", 131_073, tolerance),
        ("orders", k + 11, orders),
        ("ledgers", last + 1, ledgers),
    )
