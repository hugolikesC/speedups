"""Two-slot charges with a special rate only at index one."""


def cases():
    a = 5 * 10**29
    return (
        # The double root activates a rebate. Charges are 17 and 1 - 31 = -30.
        ("rebate", ("if", "==", 1, -2, 1, ("-", "x", 31), 17), -13),

        # The minimum is exactly -1. Charges are 3 * -7 = -21 and -2 * 19 = -38.
        ("margin", ("*", ("-", 3, ("*", 5, "x")),
                    ("if", "<", a, -2 * a, a - 1, 19, -7)), -59),

        # Opposite selections give 999998000000 and -999998000001.
        ("balance", ("*", ("if", ">", -1, 2, 0, -999999, 1000000),
                     ("if", "!=", 0, 1, -1, 999998, 999999)), -1),
    )
