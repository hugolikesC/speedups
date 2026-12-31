"""Two-slot costs whose large opposite contributions meet only in the sum."""


def cases():
    m = 1_000_000
    cap = 10**30
    lot = ("*", ("*", m, m), m)

    # With A = 10**18 the two products are A(A-1) and (1-A)A.
    rate = ("if", "<", cap, 1-cap, -1, lot, ("-", 1, lot))
    quantity = ("-", lot, ("-", 1, "x"))
    crossed = ("*", rate, quantity)

    # The two costs are C and -C-1, with C = (1000000 * 999999)**3.
    pair = ("*", ("-", m, "x"), ("+", 999999, "x"))
    volume = ("*", pair, ("*", pair, pair))
    direction = ("-", 1, ("*", 2, ("*", "x", "x")))
    residual = ("-", ("*", volume, direction), "x")

    # At zero pay 37 - 10**18. At one pay 10**18 + 5.
    # The outer test sees zero then -1. The inner roots are 0, 1 and 1/2.
    settlement = ("if", ">=", -cap, cap-1, 0,
                  ("if", "==", 1, -1, 0, ("-", 37, lot), 94),
                  ("if", ">", 4, -4, 1, ("+", lot, 5), 97))

    return (("crossed", crossed, 0),
            ("residual", residual, -1),
            ("settlement", settlement, 42))
