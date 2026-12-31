"""Two consecutive billing periods with signed charges and credits."""


def cases():
    # The test values are exactly 0 and 1 despite cancellation.
    rebate = ("if", "!=", 10**30, 1 - 10**30, 0, -17, 0)
    discount = ("*", rebate, ("+", 2, "x"))

    # A half-period cutoff and a double root activate opposite entries.
    credit = ("if", "<", 0, 2, -1, -1_000_000, 0)
    debit = ("if", ">=", -1, 2, -1, 1_000_000, 0)
    transfer = ("+", credit, debit)

    # The fixed zero guard leaves a varying price with a zero sum.
    price = ("if", ">", 0, 1, 0, -1_000_000, 1_000_000)
    invoice = ("if", "!=", 0, 0, 0, 0, ("*", price, ("+", 999_999, "x")))

    return (
        ("discount", discount, -51),  # 0 and -51 from three rebates
        ("transfer", transfer, 0),  # -1,000,000 and 1,000,000
        ("invoice", invoice, -1_000_000),  # 999,999,000,000 and -1,000,000,000,000
    )
