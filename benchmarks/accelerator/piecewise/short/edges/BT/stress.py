def cases():
    # Identical tests and zero factor sums. The products are -35 and -35.
    shared = ("*", ("if", "<", 1, 0, -1, 7, -7),
                   ("if", "<", 1, 0, -1, -5, 5))

    # Both tests select only position one here. The values are -36 and -15.
    m = 10**30
    fee = ("if", "==", m, 1 - m, -1, 11, 2)
    rate = ("if", ">=", 0, 1, -1, ("-", "x", 5), 9)
    coincident = ("*", ("-", fee, 6), ("+", rate, "x"))

    # The strict test complements the last test. The middle one includes zero.
    # At zero we get 9 * (2 + 1) = 27. At one we get 5 * (2 - 3) = -5.
    strict = ("if", ">", 1, 0, 0, 5, 9)
    inclusive = ("if", ">=", 1, 0, 0, 2, -3)
    opposite = ("if", "<=", 1, 0, 0, -1, 3)
    polarity = ("*", strict, ("-", inclusive, opposite))

    return (("shared", shared, -70),
            ("coincident", coincident, -51),
            ("polarity", polarity, 22))
