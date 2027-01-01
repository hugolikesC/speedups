"""Signed production scores with six volume-dependent adjustment rates."""


def _rates(tests):
    # Each stage changes from a growing charge to a declining credit or back.
    return tuple(("if", op, a, b, c,
                  ("+", 2*i + 11, ("*", i + 1, "x")),
                  ("-", 2*i + 9, ("*", 2*i, "x")))
                 for i, (op, a, b, c) in enumerate(tests, 1))


def _chain(rates):
    value = rates[0]
    for rate in rates[1:]:
        value = ("*", value, rate)
    return value


def cases():
    # Adjacent events, a double root and simultaneous changes on a short run.
    edges = (("<=", 0, 3), ("!=", 3, 4), (">=", 4, 7),
             ("<", 5, 10), ("==", 7, 7), (">", 10, 18))
    short = _rates((op, 1, -a-b, a*b) for op, a, b in edges)

    # Half-index boundaries. Carry a signed setup adjustment into each stage.
    pairs = ((10001 + 2*i, 320001 - 2*i) for i in range(6))
    ramps = _rates((">", -4, 2*(a+b), -a*b) for a, b in pairs)
    shifted = ramps[0]
    for i, rate in enumerate(ramps[1:], 1):
        shifted = ("*", ("-", shifted, 13*i), rate)

    # Paired limits one unit either side of each square isolate a single lot.
    near = (10**15 - d for d in (49, 28, 7))
    tiers = _rates(("<", 1, 0, s - t*t) for t in near for s in (-1, 1))
    weighted = ("*", ("*", "x", "x"), _chain(tiers))

    # Three departments share a review point but have distinct secondary dates.
    m = 10**12
    dates = (0, 1, m-1, m+1, 2*m-1, 2*m)
    a, b, c, d, e, f = _rates(("==", -1, m+t, -m*t) for t in dates)
    grouped = ("*", ("+", ("*", a, b), 11),
               ("*", ("-", ("*", c, d), 9), ("+", ("*", e, f), 3)))
    return (("edges", 19, _chain(short)), ("setup", 200000, shifted),
            ("tiers", 10**15, weighted), ("review", 2*m+1, grouped))
