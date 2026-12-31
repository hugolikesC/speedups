"""Seat and staffing forecasts with a single forbidden comparison threshold."""


def positive():
    return (
        ("staffing",
         "sum(7 if a*x*x + b*x + c < 0 else (4 if d*x*x + e*x + f == 0 "
         "else (2 if g*x*x + h*x + i > 0 else 1)) for x in range(n))",
         {"n": 10, "a": 1, "b": -8, "c": 12, "d": 1, "e": -8, "f": 7,
          "g": -1, "h": 9, "i": -8}, 36),
        ("seating",
         "sum((3 + x if a*x*x + b*x + c >= 0 else 1) * "
         "(2 if d*x*x + e*x + f != 0 else 1) + "
         "(3 if g*x*x + h*x + i <= 0 else 0) for x in range(n))",
         {"n": 7, "a": -1, "b": 6, "c": -5, "d": 1, "e": -6, "f": 8,
          "g": 1, "h": -5, "i": 6}, 58),
    )


def cases():
    (_, staff, p, _), (_, seats, q, _) = positive()
    return (
        ("strict", staff.replace("< 0", "< 1"), p.copy()),
        ("negative", staff.replace("== 0", "== -9"), p.copy()),
        ("maximum", staff.replace("> 0", "> 1000000"), p.copy()),
        ("named", staff.replace("< 0", "< cutoff"), dict(p, cutoff=6)),
        ("inclusive", seats.replace(">= 0", ">= 4"), q.copy()),
        ("doubled", seats.replace("!= 0", "!= unit + unit"), dict(q, unit=4)),
        ("minusone", seats.replace("<= 0", "<= -1"), q.copy()),
        ("moving", seats.replace(">= 0", ">= x*x + minimum"), dict(q, minimum=1)),
    )
