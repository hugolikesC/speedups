"""Small exact sums that distinguish marginal, joint and higher moments."""


def cases():
    a, b, c, d = (("col", 0, k) for k in range(4))

    # The marginal histograms stay fixed when the fourth field reverses.
    aligned = ((-3, 97, 11, -2), (-1, 43, 14, -2), (1, 5, 16, 2), (3, 5, 4, 2))
    reversed_sign = tuple((x, u, v, -y) for x, u, v, y in aligned)
    yield "aligned", (aligned,), ("*", a, d)
    yield "reversed", (reversed_sign,), ("*", a, d)

    # The two centered columns have inner product one. The constant is
    # subtracted on each row, leaving one after the final cancellation.
    readings = (
        (83, 999_998, 7, -999_999),
        (84, 999_999, 7, -1_000_000),
        (85, 1_000_000, 7, -999_998),
    )
    centered = ("*", ("-", b, 999_999), ("+", d, 999_999))
    yield "nearzero", (readings,), ("-", ("*", 1_000_000, centered), 333_333)

    # Only tables zero and seven appear. Some terms use just one endpoint.
    first = ((9, 1, 17, 4), (9, 1, 17, 4), (9, -2, 29, -8))
    middle = (((0, 0, 0, 0), (0, 0, 0, 0)),) * 6
    last = ((3, 22, 14, -2), (-3, 23, 19, 2))
    mixed = ("*", ("-", ("col", 7, 0), b), ("col", 7, 3))
    yield "skipped", (first, *middle, last), ("+", ("*", b, d), mixed)

    # Each factor separately has zero sum. The two factors share rows.
    left = ((-2, 100, 3, 8), (2, -50, -3, 5))
    right = ((8, 1, 7, 4), (5, 2, 9, 1), (4, -3, 11, -5))
    x = ("*", a, ("col", 1, 1))
    y = ("*", ("col", 1, 3), c)
    yield "crossed", (left, right), ("*", x, y)

    # Both cross terms of the square must survive collection.
    pairs = ((-3, 1, -3, 5), (-1, 1, 1, 5), (1, 1, 3, 5), (3, 1, -1, 5))
    gap = ("-", a, c)
    yield "squared", (pairs,), ("*", gap, gap)

    # Even the full two-column histograms agree in these last two cases.
    for label, sign in (("even", 1), ("odd", -1)):
        rows = tuple((x, y, 17, sign * x * y) for x in (-1, 1) for y in (-1, 1))
        yield label, (rows,), ("*", ("*", d, a), b)
