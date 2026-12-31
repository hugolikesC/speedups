"""Static scheduling expressions with exact, unsimplified expected trees."""


def _block(op, first):
    # Add two pairs of adjusted positions, preserving both inner additions.
    a, b, c, d = ((op, "x", i) for i in range(first, first+4))
    return ("+", ("+", a, b), ("+", c, d))


def cases():
    n = 10**15
    limit = 10**30
    unit = 10**6
    x = "x"

    closing = (
        "closing",
        "sum((base - ((x - (-2)) * (rebate if a*x*x + b*x + c == 0 else (x - 4)))) for x in range(n))",
        dict(n=n, base=-unit, rebate=unit, a=1, b=1-2*n, c=n*(n-1)),
        (n, ("-", -unit, ("*", ("-", x, -2),
                          ("if", "==", 1, 1-2*n, n*(n-1), unit, ("-", x, 4))))),
    )

    empty = (
        "empty",
        "sum(((0 * (x + low)) + (((-1000000) - high) if lo*x*x + mid*x + hi <= 0 else ((x - x) * 0))) for x in range(n))",
        dict(n=0, low=-unit, high=unit, lo=-limit, mid=limit, hi=limit),
        (0, ("+", ("*", 0, ("+", x, -unit)),
             ("if", "<=", -limit, limit, limit, ("-", -unit, unit), ("*", ("-", x, x), 0)))),
    )

    factors = (
        "factors",
        "sum((((x + 3) if a*x*x + b*x + c < 0 else (x - 3)) * ((x - 2) if d*x*x + e*x + f >= 0 else (-2))) for x in range(n))",
        dict(n=23, a=1, b=-14, c=33, d=-1, e=18, f=-72),
        (23, ("*", ("if", "<", 1, -14, 33, ("+", x, 3), ("-", x, 3)),
                   ("if", ">=", -1, 18, -72, ("-", x, 2), -2))),
    )

    nested = (
        "nested",
        "sum((((x - (offset - x)) if d*x*x + e*x + f < 0 else (x * (-4))) "
        "if a*x*x + b*x + c != 0 else ((-7) if g*x*x + h*x + j > 0 else (x + 1))) for x in range(n))",
        dict(n=18, offset=-6, d=0, e=1, f=-5, a=1, b=-16, c=64, g=0, h=1, j=-7),
        (18, ("if", "!=", 1, -16, 64,
              ("if", "<", 0, 1, -5, ("-", x, ("-", -6, x)), ("*", x, -4)),
              ("if", ">", 0, 1, -7, -7, ("+", x, 1)))),
    )

    square = ("*", x, x)
    fourth = ("*", square, square)
    eighth = (
        "eighth",
        "sum((((((x * x) * (x * x)) * ((x * x) * (x * x))) - (x * x)) "
        "if a*x*x + b*x + c > 0 else ((-1) * ((x * x) - 1))) for x in range(n))",
        dict(n=n-127, a=1, b=0, c=-49),
        (n-127, ("if", ">", 1, 0, -49,
                 ("-", ("*", fourth, fourth), square), ("*", -1, ("-", square, 1)))),
    )

    right = x
    for price in range(22, 0, -1):
        right = ("-", price, right)
    depth = (
        "depth",
        "sum(((1 - (2 - (3 - (4 - (5 - (6 - (7 - (8 - (9 - (10 - (11 - "
        "(12 - (13 - (14 - (15 - (16 - (17 - (18 - (19 - (20 - (21 - (22 - x)))))))))))"
        "))))))))))) if a*x*x + b*x + c >= 0 else ((-1) - x)) for x in range(n))",
        dict(n=97, a=-1, b=50, c=-625),
        (97, ("if", ">=", -1, 50, -625, right, ("-", -1, x))),
    )

    capacity = (
        "capacity",
        "sum(((((((x + 1) + (x + 2)) + ((x + 3) + (x + 4))) + "
        "(((x + 5) + (x + 6)) + ((x + 7) + (x + 8)))) - "
        "(((x + 9) + (x + 10)) + ((x + 11) + (x + 12)))) "
        "if a*x*x + b*x + c <= 0 else "
        "((((x - 1) + (x - 2)) + ((x - 3) + (x - 4))) - "
        "((((x - 5) + (x - 6)) + ((x - 7) + (x - 8))) - "
        "(((x - 9) + (x - 10)) + ((x - 11) + (x - 12)))))) for x in range(n))",
        dict(n=32, a=1, b=-20, c=51),
        (32, ("if", "<=", 1, -20, 51,
              ("-", ("+", _block("+", 1), _block("+", 5)), _block("+", 9)),
              ("-", _block("-", 1), ("-", _block("-", 5), _block("-", 9))))),
    )

    priority = (
        "priority",
        "sum((((x * -2) - ((-3) - x)) + 4 * (x - 1) if day2*x*x + day22*x + day_2 != 0 "
        "else gate - 2 * x - -5) for x in range(n))",
        dict(n=16, day2=limit, day22=-limit, day_2=0, gate=-29),
        (16, ("if", "!=", limit, -limit, 0,
              ("+", ("-", ("*", x, -2), ("-", -3, x)), ("*", 4, ("-", x, 1))),
              ("-", ("-", -29, ("*", 2, x)), -5))),
    )
    return closing, empty, factors, nested, eighth, depth, capacity, priority
