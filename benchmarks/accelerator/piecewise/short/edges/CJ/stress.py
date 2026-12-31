"""Two-index costs with shifted thresholds."""


def cases():
    # The threshold crosses between samples. Both pay the fixed charge.
    # At zero 13 + 4 = 17. At one 13 - 9 = 4.
    crossing = ("+", 13, ("if", "<", 0, -3, 1, ("*", -9, "x"), 4))

    # The large terms leave exactly one, cancelling the offset at one.
    # At zero the cost is -5. At one 12 - 1 = 11.
    limit = 10**30
    contact = ("if", "==", 1 - limit, limit, -1, ("-", 12, "x"), -5)

    # The thresholds differ by one, so each index hits one boundary.
    # At zero -2 times 7 gives -14. At one 5 times -3 gives -15.
    staggered = ("*", ("if", ">=", 0, 1, -1, 5, -2),
                      ("if", "<=", 0, 1, 0, 7, -3))

    return (("crossing", crossing, 21),
            ("contact", contact, 6),
            ("staggered", staggered, -29))
