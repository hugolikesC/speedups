"""Two-position totals with unit changes beside large coefficients."""


def cases():
    m = 10**30

    # The strict test leaves +1 at x=1. The two charges are -3 and 8.
    nudge = ("if", ">", m, 1, -m, ("+", 7, "x"), -3)

    # Equality reverses the sign only at x=1. The charges are
    # 1000000000000000000 and -1000000000000000007.
    block = ("*", 1000000, ("*", 1000000, 1000000))
    sign = ("if", "==", 1 - m, -1, m, -1, 1)
    balance = ("-", ("*", sign, block), ("*", 7, "x"))

    # The outer guard goes from zero to -1. The inner guard reaches -1
    # from a positive constant. The charges are 5 and -3 times 12, or -36.
    rate = ("if", "<", -m, -1, m, -3, 4)
    nested = ("if", "!=", -m, m - 1, 0, ("*", rate, ("+", "x", 11)), ("-", 5, "x"))

    return (
        ("nudge", nudge, 5),
        ("balance", balance, -7),
        ("nested", nested, -31),
    )
