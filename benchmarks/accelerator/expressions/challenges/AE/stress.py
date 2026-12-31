"""Noncontiguous subtrees and uneven branches in grouped arithmetic."""


def _c(i, k):
    return "col", i, k


def _power(term, n):
    if n == 1:
        return term
    half = n // 2
    return "*", _power(term, half), _power(term, n - half)


def cases():
    # Paths from the root end at depths four, two and one.
    r = ((1, 0, 1, 9), (2, 1, 0, -5))
    a = ((1, 10, 0, 0), (2, 20, 0, 0))
    b = ((0, 1, 3, 0), (1, 2, -2, 0))
    c = ((0, 30, 10, 0), (0, 40, 20, 0))
    d = ((0, 4, 0, 0), (0, -1, 0, 1))
    e = ((0, 0, 2, 0), (0, 0, 5, 1))
    f = ((30, 1, 0, 0), (40, 2, 0, 0))
    g = ((7, 0, 2, 0), (-3, 0, 3, 0), (-3, 0, 3, 0))
    edges = ((0, 0, "==", 0), (0, 1, "<=", 0), (1, 1, "==", 2),
             (0, 2, "!=", 3), (2, 1, ">", 3), (3, 1, "==", 0), (6, 1, "<", 2))
    expr = ("*", ("-", _c(7, 0), _c(5, 2)), ("+", _c(4, 1), _c(2, 2)))
    yield "braid", (r, a, b, c, d, e, f, g), edges, 3, expr

    # Move the shallow leaf to the end, remap the indices and distribute.
    edges = ((0, 1, "<=", 0), (0, 0, "==", 0), (1, 1, ">", 3),
             (2, 1, "==", 2), (4, 1, "==", 0), (5, 1, "<", 2), (0, 2, "!=", 3))
    scale = ("+", _c(7, 1), _c(1, 2))
    expr = ("-", ("*", _c(6, 0), scale), ("*", _c(3, 2), scale))
    yield "reordered", (r, b, a, e, c, f, g, d), edges, 3, expr

    # The unconstrained child at position two has constrained descendants.
    tables = (
        ((2, 0, 0, 11), (-3, 0, 0, -6)),
        ((4, 0, 2, 0), (5, 0, -3, 0)),
        ((3, 1, 0, 0), (-2, 3, 0, 0)),
        ((0, 4, 0, 3), (0, 5, 0, -2)),
        ((0, 1, 2, 0), (0, 3, 4, 0), (0, 3, 4, 0)),
        ((7, 7, 7, 7),) * 2,
        ((0, 5, 0, 2), (0, -1, 0, 4)),
    )
    edges = ((0, 0, "==", 2), (0, 3, "*", 1), (1, 0, "==", 1),
             (2, 1, ">=", 1), (0, 0, "*", 2), (4, 2, "==", 3))
    expr = ("*", ("+", _c(3, 3), 1), ("*", _c(2, 0), _c(6, 1)))
    yield "detached", tables, edges, 0, expr

    # Each edge still has a witness, but no row of table four serves both.
    stranded = tables[:2] + (tables[2][:1],) + tables[3:6] + (tables[6][1:],)
    yield "stranded", stranded, edges, 0, -9

    # Six deep links contribute 64 choices before a strict root filter.
    m = 1_000_000
    root = ((1, -1, 11, 0), (1, -1, 11, 0), (1, 1, -2, 0), (1, 0, 999, 0))
    chain = (((1, 1, 1, m),) * 2,) * 6
    gate = ((0, -1, 0, 0),) * 8 + ((0, 1, 0, 0),) * 8
    edges = tuple((i, 0, "==", 0) for i in range(6)) + ((0, 1, "<", 1),)
    expr = ("-", _power(_c(6, 3), 24), _power(m, 24))
    yield "lategate", (root,) + chain + (gate,), edges, 2, expr

    # Two separated children must accept the same parent row.
    tables = (
        ((-7, 1, 0, 0),),
        ((1, 2, 5, 10), (1, 5, 2, 20), (1, 2, 2, 30)),
        ((4, 0, 0, 3), (5, 0, 0, 3)),
        ((0, 2, 0, 0),),
        ((0, 0, 0, -1), (0, 0, 0, 1)),
        ((3, 0, 0, 2),) * 2,
    )
    edges = ((0, 1, "==", 0), (0, 2, "<", 3), (1, 1, "==", 1),
             (3, 0, ">=", 3), (1, 2, "==", 3))
    expr = ("+", _c(1, 3), ("-", _c(2, 0), _c(5, 0)))
    yield "fork", tables, edges, 0, expr

    # Only positions one and seven enter the formula. Hidden links align signs.
    blank = (0, 0, 0, 0)
    tables = (
        ((-12, 0, 1, 1),),
        ((1, 0, 0, 0), (-1, 0, 0, 0)),
        (blank,) * 2,
        (blank,),
        ((0, 0, 1, 0), (0, 0, -1, 0)),
        ((0, 1, 0, 0), (0, -1, 0, 0)),
        (blank,) * 3,
        ((1, 0, 0, m), (-1, 0, 0, -m)),
    )
    edges = ((0, 1, "!=", 0), (0, 1, "==", 1), (2, 1, "==", 2),
             (1, 0, "==", 2), (4, 2, "==", 1), (0, 2, ">=", 3), (5, 1, "==", 0))
    expr = _power(("-", _c(7, 3), _c(1, 0)), 6)
    yield "highfield", tables, edges, 0, expr
    yield "emptybridge", tables[:2] + ((),) + tables[3:], edges, 0, expr
