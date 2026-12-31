"""Signed tariff adjustments summed before rounding."""


def cases():
    # Ranked rooftop solar forecasts give net imports in picowatt-hours.
    # Negative imports earn a credit. Prices in cents per kWh change
    # beyond 75000 ranks either side of balance. Divide the sum by 10**15.
    offset = ("-", "x", 100_000)
    energy = ("*", offset, ("*", offset, offset))
    standard = ("*", energy, ("if", "<", 0, 1, -100_000, 8, 26))
    extreme = ("*", energy, ("if", "<", 0, 1, -100_000, 3, 42))
    bill = ("if", ">", 1, -200_000, 25_000 * 175_000, extreme, standard)

    # A carrier models pickup time on a 15-decimal grid with triangular
    # weights. Early pickups earn credits and late pickups incur penalties.
    # The middle 2 percent is free. The signed adjustment uses (z / n)^7.
    n = 10**15
    scale = ("*", 1_000, ("*", 1_000_000, 1_000_000))
    z = ("-", ("*", 2, "x"), scale)
    square = ("*", z, z)
    seventh = ("*", ("*", square, z), ("*", square, square))
    weight = ("if", "<", 0, 2, -n, "x", ("-", scale, "x"))
    rate = ("if", "<=", 1, -n, (49 * n // 100) * (51 * n // 100),
            0, ("if", "<", 0, 2, -n, 15, 60))
    # Divide the weighted numerator by n**7 times the sum of weights.
    adjustment = ("*", weight, ("*", rate, seventh))
    return (("solar", 200_000, bill), ("pickup", n, adjustment))
