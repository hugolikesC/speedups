"""Signed two-position cost adjustments."""


def cases():
    # At zero the strict inner test fails, giving -7. At one the
    # other branch lands on its root and gives -4 * 2 = -8.
    split = ("if", ">=", -1, 0, 0,
             ("if", "<", -3, 2, 0, 90, ("-", "x", 7)),
             ("if", "==", -5, 8, -3, ("*", -4, ("+", 1, "x")), 99))

    # The large terms leave -1 at one. Paired products are
    # 3 * -2 = -6 at zero and -11 * -3 = 33 at one.
    limit = 10**30
    paired = ("*", ("if", "!=", -limit, limit - 1, 0, -11, 3),
              ("if", "<=", 0, -1, 0,
               ("if", ">", -7, 5, 1, -2, ("-", "x", 4)), 70))

    # The outer quadratic vanishes at both endpoints. The results
    # are 10**24 at zero and -(10**24) - 7 at one.
    square = ("*", "x", "x")
    fourth = ("*", square, square)
    shift = ("if", "<", -4, -1, 2, -1000000, 1000000)
    credit = ("*", ("*", 1000000, 1000000), ("*", 1000000, shift))
    offset = ("-", ("if", ">", -1, 1, 0, 17, credit),
              ("*", 7, ("*", fourth, fourth)))

    return (("split", split, -15), ("paired", paired, 27), ("offset", offset, -7))
