"""A double root at the final included point in every case."""


def _touch(root, relation, yes, no, scale=1):
    return ("if", relation, scale, -2 * scale * root, scale * root * root, yes, no)


def _eighth(expr):
    for _ in range(3):
        expr = ("*", expr, expr)
    return expr


def cases():
    top = 10**15
    single = _touch(0, ">=", -1000000, 1000000, -(10**30))

    amount = ("+", "x", 1)
    fence = ("-", _touch(top - 1, "==", amount, 0), _touch(top, "==", amount, 0))

    # Sum successive eighth-power differences until the final refund.
    power = _eighth("x")
    increase = ("-", _eighth(amount), power)
    refund = _touch(top - 2, "<", increase, ("-", 37, power), -1)

    # The product (x-r)(x-r+1) is nonpositive only on the last two integers.
    r = top - 3
    gate = ("if", "<=", 1, 1 - 2 * r, r * (r - 1), 1, 0)
    pair = ("*", gate, _touch(r, ">", ("-", 0, "x"), amount))

    r = top - 4
    nearby = ("if", "<", 1, -2 * r, r * r - 6, ("+", "x", 3), -1)
    band = _touch(r, "!=", nearby, -5, -1)

    radius = 10**12
    odds = ("+", ("*", 2, "x"), 1)
    scaled = _touch(radius, "<=", ("*", "x", "x"), odds, 10**6)

    # Moving the constant by one changes the number of matching indices.
    r = top - 5
    below = ("if", "<=", 1, -2 * r, r * r - 1, 11, 0)
    above = ("if", "<=", 1, -2 * r, r * r + 1, 13, 0)
    penny = ("+", ("+", below, _touch(r, "<=", 7, 0)), above)

    r = top - 6
    final_pair = _touch(r, "!=", ("*", -3, "x"), 8)
    sliver = ("if", ">", 0, top, 1 - top * (r - 1), final_pair, -1)

    return (
        ("single", 1, single, -1000000),
        ("fence", top, fence, top),
        ("refund", top - 1, refund, 37),
        ("pair", top - 2, pair, 2),
        ("band", top - 3, band, top - 4),
        ("scaled", radius + 1, scaled, 2 * radius**2),
        ("penny", top - 4, penny, 29),
        ("sliver", top - 5, sliver, 8 - 4 * (r - 1)),
    )
