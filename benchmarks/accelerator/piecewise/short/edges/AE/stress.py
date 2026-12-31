"""Two-position pricing rules with flat and linear thresholds."""


def cases():
    scale = 10**30
    flat = ("if", "==", 0, 0, 0,
            ("if", "<", 0, 0, -7, ("-", ("*", 9, "x"), 4), -9),
            77)
    expiry = ("*", ("+", 4, "x"),
              ("if", "<=", 0, -scale, scale, -3, 9))
    adjustment = ("-", ("*", ("if", "!=", 0, 1, 0, 11, -5),
                             ("if", ">", 0, scale, 1 - scale, -3, 7)),
                  "x")
    return (
        # Both tests stay true. The charges are -4 and 5.
        ("flatcredit", flat, 1),
        # The falling line reaches zero. Charges are 4*9 = 36 and 5*(-3) = -15.
        ("expiry", expiry, 21),
        # The rising line ends at +1. Charges are -5*7 = -35 and 11*(-3)-1 = -34.
        ("adjustment", adjustment, -69),
    )
