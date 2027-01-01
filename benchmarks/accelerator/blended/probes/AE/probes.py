"""Signed floor changes, shared cuts and exact cubic coefficient limits."""


def probes():
    x, y = "x", "y"
    limit = 10**15

    # All 40 leaves contribute. Substituting y = -limit*(x+1) gives
    # -10**193 times (x+1)**3, with four large negative coefficients.
    scale = 10000
    for _ in range(5):
        scale = ("*", scale, scale)
    for _ in range(5):
        scale = ("*", scale, 10000)
    packed = (7, -limit, -limit, 1, ("*", scale, ("*", y, ("*", y, y))))

    # The changes are X-1, X**2-1 and X**5-1 in the packed representation.
    # Each falls exactly on a bit-length boundary in the decoder.
    def before(stop, term):
        return ("if", x, "<", 0, 1, -stop, ("-", term, 1), 0)

    edges = ("+", before(2, x),
             ("+", before(4, ("*", x, x)), before(7, ("*", x, y))))
    decoder = (9, 2, -6, 5, edges)

    # The descending line skips the root 2 but hits -4 on day four.
    skipped = (8, -5, 10, 3, ("if", y, "==", -1, -2, 8, ("-", x, y), 0))

    # The adjacent y roots 0 and 1 cover exactly 3 <= x < 6. Both
    # factors switch at the same endpoints, with a duplicate cut between.
    first = ("if", x, "<", 1, -8, 12, ("+", x, 3), -4)
    second = ("if", y, "!=", 1, -1, 0, ("*", x, y), ("*", y, y))
    merged = (10, 2, -5, 3, ("*", first, second))

    # Every numerator from -1 down to -7 rounds to the repeated root -1.
    flat = (7, -1, -1, 7, ("if", y, ">=", -1, -2, -1,
                            ("*", ("-", x, y), ("*", y, y)), -999))

    # The only negative y occurs at the final x, a double root.
    # Sum the cubes, then add 7 minus that last index.
    last = limit - 1
    correction = ("if", x, "==", 1, -2*last, last*last, ("-", 7, x), 42)
    tail = ("if", y, "<", 0, 1, 0, correction, 0)
    huge = (limit, -1, limit-2, limit, ("+", ("*", x, ("*", x, x)), tail))
    return packed, decoder, skipped, merged, flat, huge
