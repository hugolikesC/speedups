"""Checks for turning integer comparisons into intervals of a floor line."""


def probes():
    size = 10**15

    # Descending readings start at 2, -1, -3. Only -1 hits a root.
    # Both cuts for the missed root -2 map to the same position.
    jump = (8, -8, 7, 3, ("if", "y", "!=", -1, -3, -2,
                          ("*", "x", "y"), 83))

    # The entire line rounds to -1, including the last exact division.
    # The selected cubic adds x**3 + x**2, and the inner test is inactive.
    flat = (size, -1, -1, size, ("if", "y", "==", 1, 2, 1,
                                ("*", ("-", "x", "y"), ("*", "x", "x")),
                                ("if", "x", "<", 1, 0, -size**2, 7, 8)))

    # The repeated real root 13/2 contributes no integer positions.
    # The inner strict comparison accepts precisely the levels -1, 0, 1.
    tangent = (14, 5, -8, 7, ("if", "x", "<=", 4, -52, 169, -999,
                             ("if", "y", "<", 3, -1, -8, "x", "y")))

    # Both factors switch at x=5 and 7. The adjacent x roots create
    # singleton pieces against the same two-row y plateau.
    overlap = (13, 2, -4, 3, ("*",
               ("if", "x", "==", 1, -11, 30, ("-", 0, "x"), ("+", "x", "y")),
               ("if", "y", "==", 0, 1, -2, ("*", "y", "x"), ("*", "y", "y"))))

    # y reaches -(size-1)**2 only on the final row. Its exceptional
    # charge is (size-1)**4, after a long run of x*y.
    endpoint = (size, -size, size - 1, 1,
                ("if", "y", ">", 0, 1, (size - 1)**2,
                 ("*", "x", "y"), ("-", 0, ("*", "y", ("*", "x", "x")))))

    # The same mixed cubic appears in two multiplication orders.
    # It cancels only on the suffix where y <= -3.
    scale = ("*", -10000, 10000)
    first = ("*", scale, ("*", "x", ("*", "y", "y")))
    second = ("*", ("*", scale, "y"), ("*", "y", "x"))
    cancel = (19, -34, 20, 55, ("-", first,
                               ("if", "y", "<=", 0, 1, 3, second, 17)))
    return jump, flat, tangent, overlap, endpoint, cancel
