"""Two-slot charges at strict and inclusive tariff boundaries."""


def cases():
    limit = 10**30
    return (
        # x(x-1) is zero at both slots. Charges are 3-0 = 3 and 4-2 = 2.
        ("adjacent",
         ("-", ("if", "<=", 1, -1, 0, ("+", 3, "x"), -7),
               ("if", "<", 1, -1, 0, 29, ("*", 2, "x"))),
         5),
        # Scores go from (0, 1) to (-1, 0). Charges are 3*11 = 33 and -7*3 = -21.
        ("cancellation",
         ("*", ("if", ">=", limit - 1, -limit, 0, 3, -7),
               ("if", ">", -limit, limit - 1, 1, 11, ("+", 2, "x"))),
         12),
        # At zero, -x > 0 fails and gives -4. At one, 1-x <= 0 gives 13-7 = 6.
        ("handover",
         ("if", "<", 0, 1, -1,
          ("if", ">", 0, -1, 0, 90, -4),
          ("if", "<=", 0, -1, 1, ("-", 13, ("*", 7, "x")), 99)),
         2),
    )
