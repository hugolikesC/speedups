"""Eight trees mixing strict and inclusive comparisons in both directions."""


def _keys(column, *values):
    filler = (91, -83, 74, -65)
    return tuple(filler[:column] + (v,) + filler[column + 1:] for v in values)


def cases():
    # Both strict arms need an extreme. Both inclusive arms retain ties.
    tied = _keys(0, 0, 1, -1, 0)
    star = ((0, 0, "<", 0), (0, 0, "<=", 0), (0, 0, ">", 0), (0, 0, ">=", 0))
    yield "hinge", (tied,) * 5, star, 0, ("-", ("col", 2, 0), ("col", 4, 0))

    chain = (
        _keys(0, 1, -1, 0),
        _keys(1, 1, 0),
        _keys(2, 0, 1),
        _keys(3, 0, 1),
        _keys(0, 0, 1, -1),
    )
    edges = ((0, 0, "<", 1), (1, 1, ">=", 2), (2, 2, "<=", 3), (3, 3, ">", 0))
    left = ("-", ("col", 1, 1), ("col", 2, 2))
    right = ("-", ("col", 3, 3), ("col", 4, 0))
    yield "zigzag", chain, edges, 0, ("*", left, right)

    # Different incoming and outgoing fields. Each branch loses a row
    # which looked usable when only the root comparison was considered.
    fork = (
        ((0, 0, 9, 1), (1, 1, 9, -1), (1, 0, -6, 2), (-1, -1, 4, 10)),
        ((0, 7, 11, 1), (1, 8, 13, 2), (2, 9, 17, 0)),
        ((0, 11, 0, 1), (-1, 12, 1, 2), (1, 13, -1, 3)),
        _keys(1, 0, 1),
        _keys(3, 1, 0),
    )
    edges = ((0, 0, "<=", 0), (0, 1, ">=", 2), (1, 3, ">", 1), (2, 0, "<", 3))
    first = ("-", ("col", 1, 3), ("col", 3, 1))
    second = ("-", ("col", 4, 3), ("col", 2, 0))
    yield "fork", fork, edges, 2, ("*", ("col", 0, 3), ("+", first, second))

    low, high = -1_000_000, 1_000_000
    extremes = (
        ((low, high, 77, low),),
        _keys(0, low, high, high),
        _keys(1, low, high, low),
        _keys(3, high, low),
        _keys(2, low, high),
    )
    edges = ((0, 1, "<=", 0), (0, 0, ">=", 1), (1, 0, ">", 3), (2, 1, "<", 2))
    left = ("*", ("col", 1, 0), ("col", 2, 1))
    right = ("*", ("col", 3, 3), ("col", 4, 2))
    yield "extremes", extremes, edges, 3, ("*", left, right)

    # The negative copies turn the third comparison back into an
    # increasing constraint. The last bound alone changes feasibility.
    base = (
        ((0, 7, -8, 0),),
        _keys(0, 0, 1),
        ((0, 0, 8, 4), (1, -1, 9, 5)),
        ((1, -1, 2, 6), (0, 0, 3, 7)),
    )
    edges = ((0, 0, "<", 0), (1, 0, "<=", 0), (2, 1, ">=", 1), (3, 1, ">", 0))
    for label, bound in (("blocked", -1), ("released", -2)):
        final = ((bound, -7, 0, 0), (bound, 7, 0, 0))
        yield label, base + (final,), edges, 2, ("col", 4, 1)

    # All seven edge types in one connected tree, with branches interleaved.
    braid = (
        ((0, 10, 5, 2), (1, 20, 5, -1), (0, 30, -3, 3)),
        ((8, 0, 1, 10), (6, 0, 0, 20)),
        _keys(1, 2, 1),
        _keys(3, 1, 0),
        _keys(0, 0, 1),
        _keys(2, 0, 1),
        _keys(1, 1, 0),
        _keys(3, -1, 2, 2),
    )
    edges = (
        (0, 1, "==", 3), (0, 0, "<", 1), (1, 2, ">=", 3),
        (2, 1, ">", 0), (3, 3, "<=", 2), (5, 2, "!=", 1), (6, 1, "*", 3),
    )
    left = ("-", ("col", 2, 1), ("col", 4, 0))
    right = ("+", ("col", 6, 1), ("col", 7, 3))
    yield "braid", braid, edges, 2, ("*", ("col", 0, 3), ("*", left, right))

    # Six four-row tables. The cubed gaps distribute into 64 terms.
    data = tuple(_keys(k, 1, 0, -1, 0) for k in (0, 1, 2, 3, 0, 1))
    edges = (
        (0, 0, "<=", 1), (0, 0, ">=", 2), (1, 1, ">", 3),
        (2, 2, "<", 0), (1, 1, "<=", 1),
    )
    left = ("-", ("col", 1, 1), ("col", 3, 3))
    right = ("-", ("col", 4, 0), ("col", 2, 2))
    gaps = ("*", left, right)
    yield "cubed", data, edges, 0, ("*", ("*", gaps, gaps), gaps)
