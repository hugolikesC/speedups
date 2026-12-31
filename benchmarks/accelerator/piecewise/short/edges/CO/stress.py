"""Two-index charges with a single active arithmetic branch."""


def cases():
    # The guard is positive at both endpoints but negative halfway between.
    charge = ("*", ("-", ("*", 9, "x"), 4), ("+", ("*", 7, "x"), 3))
    between = ("if", ">", 8, -8, 1, charge, -333)

    # Both samples are exact roots, so the eighth-degree rebate applies.
    power = ("*", 1000, ("-", 1, "x"))
    for _ in range(3):
        power = ("*", power, power)
    roots = ("if", "!=", 10**30, -(10**30), 0, 999, ("-", 17, power))

    # Alternating inclusive and strict tiers all meet zero at the second index.
    balance = ("-", ("*", 2, "x"), 1)
    for _ in range(4):
        balance = ("*", 1000000, balance)
    balance = ("+", balance, ("*", 7, "x"))
    for k in range(1, 9):
        balance = ("if", ">=", k, -k-1, 1, balance, -k)
        balance = ("if", ">", 0, k, -k, k, balance)

    return (
        ("between", between, 38),  # -12 and 50
        ("roots", roots, -999_999_999_999_999_999_999_966),  # 17 - 10**24 and 17
        ("balance", balance, 7),  # -10**24 and 10**24 + 7
    )
