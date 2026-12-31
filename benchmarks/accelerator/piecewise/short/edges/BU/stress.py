"""Two-slot price changes at narrow quadratic boundaries."""


def cases():
    m = 10**30
    k = m // 2

    # k*(x-1)^2 - 1 dips below zero around 1. Prices are 7 and -29.
    rebate = ("if", "<", k, -m, k - 1, ("-", "x", 30), 7)

    # ((m-1)*x - 1)*(x-1) gives 1 then 0. Prices are -6 and 21.
    threshold = (
        "-",
        ("if", "<=", m - 1, -m, 1, 23, -4),
        ("if", "<", m - 1, -m, 1, 11, 2),
    )

    # The first test drops from 1 to -1 while the second rises from -1.
    # Prices are -26 from -13 times 2 and -20 from 5 times -4.
    reversal = (
        "*",
        ("if", ">", -m, m - 2, 1, -13, 5),
        ("if", ">=", m - 1, -2, -1, -4, ("+", "x", 2)),
    )
    return (
        ("rebate", rebate, -22),
        ("threshold", threshold, 15),
        ("reversal", reversal, -46),
    )
