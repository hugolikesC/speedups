"""Small algebra cases where repeated formulas depend on different row choices."""


def _difference(i, a=0, b=1):
    return "-", ("col", i, a), ("col", i, b)


def _square(node):
    return "*", node, node


def _area(i, j):
    return ("-", ("*", ("col", i, 0), ("col", j, 1)),
            ("*", ("col", i, 1), ("col", j, 0)))


def cases():
    a = ((1, 0, 0, 0), (4, 1, 0, 0))
    b = ((8, 1, 0, 0), (-1, 1, 0, 0), (2, 2, 0, 0))
    yield "offsets", (a, b), ("*", _difference(0), _difference(1))

    # The same tuple occupies two independent input positions.
    yield "twins", (a, a), _square(("-", _difference(0), _difference(1)))

    centered = ((-1, 1, 0, 0), (1, -1, 0, 0))
    small = ((0, 1, 1, 0), (1, 0, 1, 0))
    wide = ((3, 0, 1, 0), (0, 3, 1, 0))
    shared = _difference(0)
    yield "shared", (centered, small, wide), (
        "*", ("+", shared, _difference(1)), ("+", shared, _difference(2))
    )

    repeated = ((6, 1, 0, 0), (3, 1, 0, 0), (3, 1, 0, 0))
    flipped = ((1, 2, 0, 0), (4, 1, 0, 0))
    u = ("-", ("col", 0, 0), ("*", 2, ("col", 0, 1)))
    v = ("-", ("*", ("col", 1, 1), 2), ("col", 1, 0))
    yield "mirrored", (repeated, flipped), ("+", ("*", u, v), v)

    # The marginal values agree, but the two within-row correlations differ.
    aligned = ((2, 2, 0, 0), (-2, -2, 0, 0))
    opposed = ((2, -2, 0, 0), (-2, 2, 0, 0))
    yield "margins", (aligned, opposed), (
        "-", ("*", ("col", 0, 0), ("col", 0, 1)),
        ("*", ("col", 1, 1), ("col", 1, 0))
    )

    low = ((0, 0, 0, 1), (0, 0, 1, 0))
    high = ((0, 0, -1000000, 1000000), (0, 0, 1000000, -1000000))
    padding = ((0, 0, 0, 0),) * 3
    spaced = (low,) + (padding,) * 6 + (high,)
    yield "spaced", spaced, (
        "-", _square(_square(_difference(7, 3, 2))), _square(_square(_difference(0, 3, 2)))
    )

    first = ((1, 1, 0, 0), (1, 0, 0, 0))
    middle = ((1, 0, 0, 0), (0, 1, 0, 0), (-1, -1, 0, 0))
    last = ((2, -1, 0, 0), (1, 0, 0, 0))
    yield "areas", (first, middle, last), ("*", _area(0, 1), _area(1, 2))

    # Rebuild equal subtrees, reversing factor order on the second occurrence.
    c = ((0, 0, 0, 0), (2, 0, 0, 0))
    d = ((1, 0, 0, 0), (0, 1, 0, 0))
    left = ("*", ("-", _difference(0), _difference(1)), ("-", _difference(2), _difference(3)))
    right = ("*", ("-", _difference(2), _difference(3)), ("-", _difference(0), _difference(1)))
    yield "quartic", (a, a, c, d), ("*", left, right)
