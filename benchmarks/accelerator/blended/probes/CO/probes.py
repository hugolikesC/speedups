def probes():
    m = 10**15
    r = m - 2
    cube = ("*", "x", ("*", "y", "y"))
    spike = ("if", "y", "==", 1, 2*r, r*r, "y", cube)

    # A flat negative value resolves the outer test before any projection.
    flat = ("if", "y", "!=", 1, 2, 1, ("*", 10000, cube), ("-", 17, "x"))

    # The decreasing line jumps from 3 to -1. It skips both integer roots
    # of the first test but hits the two outermost levels of the second.
    skipped = ("+", ("if", "y", "==", 1, -3, 2, 10000, "x"),
               ("if", "y", ">", -1, 2, 4, "y", -7))

    # Isolated pieces at 0, 1, 2 and 13 surround a longer cubic run.
    left = ("if", "x", "==", 1, -1, 0, ("-", 11, "y"), ("*", "x", "y"))
    right = ("if", "x", "!=", 1, -15, 26, ("+", "y", "x"), ("-", 7, "x"))

    # A quadratic on the left forces the affine factor to swap sides.
    # The second term gives a separate chance to cancel all cubic terms.
    quad = ("*", ("-", "x", ("*", 2, "y")), ("+", "x", "y"))
    linear = ("-", 5, ("+", ("*", "x", 2), "y"))
    mixed = ("+", ("*", quad, linear), ("*", ("-", 5, linear), quad))

    return (
        # The fractional slope still yields y = -x throughout. Only r
        # switches arms, so replace r cubed in the sum of cubes by -r.
        (m, 1-m, 0, m, spike),
        # Adding one to the intercept changes only the final y. Both
        # final positions now take the exceptional arm and return -r.
        (m, 1-m, 1, m, spike),
        (37, -2, -1, 1000, flat),
        (21, -13, 50, 3, skipped),
        (14, 5, -9, 4, ("*", left, right)),
        (29, 7, -23, 11, mixed),
    )
