"""Two-period quotes whose alternative rates have matching totals."""


def cases():
    # Both price schedules total 10. The strict threshold excludes the tie.
    rates = ("if", "<", 2, -1, -1, ("+", 3, ("*", 4, "x")), ("-", 9, ("*", 8, "x")))

    # Each credit plan totals -4. Cancellation gives an exact root at one.
    credit = ("if", "==", 10**30, 1 - 10**30, -1, ("-", 1, ("*", 6, "x")), -2)
    weighted = ("*", ("+", 2, "x"), credit)

    # The two adjustments (5, -3) and (-6, 8) both total 2.
    first = ("if", "!=", -1, 3, 0, -3, 5)
    second = ("if", "<=", -2, 1, 1, 8, -6)
    selected = ("if", ">=", -2, 1, 0, first, second)
    net = ("-", selected, ("*", first, second))

    return (
        ("rates", rates, 4),           # 3 + 1
        ("credits", weighted, -19),    # 2*(-2) + 3*(-5) gives -4 and -15
        ("net", net, 67),              # 5 - 5*(-6) and 8 - (-3)*8 give 35 and 32
    )
