"""Short initial runs can hide high-degree growth."""


def _fourth(t):
    square = ("*", t, t)
    return ("*", square, square)


def cases():
    # Eight distinct roles. Only the booking fee applies at the first
    # eight sizes, then a million units accrue per ordered assignment.
    orders = "x"
    for j in range(1, 8):
        orders = ("*", orders, ("-", "x", j))
    roles = ("+", 7, ("*", 1000000, orders))

    # Numerator of the central basis function in nine-point interpolation.
    # Only the middle sample survives before extrapolation begins.
    t = ("-", "x", 4)
    t2 = ("*", t, t)
    inner = ("*", ("-", t2, 1), ("-", t2, 4))
    outer = ("*", ("-", t2, 9), ("-", t2, 16))
    stencil = ("*", inner, outer)

    # Two independent ordered teams of four from a growing roster.
    # Restart the roster count far from zero, then square the choices.
    age = ("-", "x", ("*", 1000000, 1000000))
    team = age
    for j in range(1, 4):
        team = ("*", team, ("-", age, j))
    roster = ("if", ">=", 0, 1, -(10**12), ("*", team, team), 0)

    # Opposite sweeps cancel drift referenced to positions zero and seven.
    # Only the unit recording charge survives the cancellation.
    base = ("*", 999999, 1000000)
    back = ("-", ("+", base, 999999), "x")
    earlier = ("-", ("+", base, 999992), "x")
    outward = _fourth(("*", "x", ("-", "x", 7)))
    inward = _fourth(("*", back, earlier))
    drift = ("if", "<", 0, 1, -500000000000, outward, ("-", 0, inward))
    sweep = ("+", 1, drift)
    return (("roles", 64, roles), ("stencil", 200000, stencil),
            ("roster", 10**15, roster), ("sweep", 10**12, sweep))
