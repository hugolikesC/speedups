"""Exact differences between nearly equal polynomial charges."""


def cases():
    x = "x"
    xx = ("*", x, x)
    h = ("*", 1000000, 1000000)
    m = ("*", h, h)

    # The paired adjustments cancel the common square, leaving -(x-11)^2.
    base, offset = ("*", m, x), ("-", x, 11)
    paired = ("*", ("+", base, offset), ("-", base, offset))
    balance = ("-", paired, ("*", base, base))

    # Two isolated indices change the net coefficient of x(x-1) from -2 to 3.
    rate = ("if", "==", 1, -150000, 5000000000, ("+", m, 3), ("-", m, 2))
    invoice = ("*", ("*", rate, x), ("-", x, 1))
    rebate = ("-", invoice, ("*", m, ("-", xx, x)))

    # The cubic increment minus one is 3x(x+1). Subtracting the
    # almost equal tariff leaves one unit per x(x+1).
    y = ("+", x, 1)
    difference = ("-", ("*", ("*", y, y), y), ("*", xx, x))
    tariff = ("*", ("-", ("*", 3, m), 1), ("*", x, y))
    marginal = ("-", ("*", m, ("-", difference, 1)), tariff)

    # Compare (x^2+h)^4 with its expansion in Horner form. Increasing
    # only the coefficient of x^2 by one survives all 95 nodes.
    z = ("+", xx, h)
    zz = ("*", z, z)
    expanded = ("+", xx, ("*", 4, h))
    expanded = ("+", ("*", expanded, xx), ("*", 6, m))
    expanded = ("+", ("*", expanded, xx), ("+", ("*", 4, ("*", m, h)), 1))
    expanded = ("+", ("*", expanded, xx), ("*", m, m))
    residual = ("-", expanded, ("*", zz, zz))

    return (
        ("balance", 37, balance),
        ("rebate", 150001, rebate),
        ("marginal", 10**12 + 39, marginal),
        ("residual", 10**15, residual),
    )
