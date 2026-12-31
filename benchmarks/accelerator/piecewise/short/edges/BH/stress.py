"""Two-period prices with credits for returns."""


def cases():
    scale = 10**30
    return (
        # A one-unit difference between large coefficients puts period one
        # exactly on the boundary. Three at -11 give -33, five at 7 give 35.
        ("rebate",
         ("*", ("+", 3, ("*", 2, "x")),
          ("if", "<", scale, 1 - scale, -1, -11, 7)),
         2),

        # Both periods are roots of x(x-1). Nine and ten million units
        # at -10**12 give -9*10**18 and -10*10**18.
        ("wholesale",
         ("*", ("*", -1000000, 1000000),
          ("if", "==", 1, -1, 0, ("*", 1000000, ("+", 9, "x")), 0)),
         -19_000_000_000_000_000_000),

        # Period zero costs 14. The nested return still uses index one,
        # so nine units at -7 give -63.
        ("refund",
         ("if", "!=", 0, 1, 0,
          ("*", ("if", "<=", 0, 1, 0, 0, -7), ("+", 8, "x")), 14),
         -49),
    )
