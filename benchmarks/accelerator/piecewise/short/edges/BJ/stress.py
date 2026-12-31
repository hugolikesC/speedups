"""Two-index tests for exact arithmetic and branch selection."""


def cases():
    unit = ("+", 1, ("*", 999, "x"))
    square = ("*", unit, unit)
    fourth = ("*", square, square)
    rate = ("if", "==", 10**30, 1 - 10**30, 0, -3, 1)
    eighth = ("*", rate, ("*", fourth, fourth))

    left = ("if", ">", 2, -4, 1, 2, -3)
    right = ("if", "<", 0, 2, -1, 17, 5)
    adjacent = ("if", "==", 1, -1, 0, ("*", left, right), 999)

    fee = ("*", 1000000, ("*", 1000000, 1000000))
    refund = ("if", "<=", -1, 2, 0, ("+", fee, 7), ("-", -9, fee))

    return (
        # The test gives 0 then 1. Charges are -3 and 1000**8.
        ("eighth", eighth, 999_999_999_999_999_999_999_997),
        # Both indices are roots. The products are 2*17 and -3*5.
        ("adjacent", adjacent, 19),
        # The two values are 10**18 + 7 and -10**18 - 9.
        ("refund", refund, -2),
    )
