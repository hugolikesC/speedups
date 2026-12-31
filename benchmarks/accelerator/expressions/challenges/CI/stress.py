"""Every case reads all four fields of a single distinguished row."""


def _fields(source):
    return tuple(("col", source, k) for k in range(4))


def _keys(field, *values):
    return tuple((99,) * field + (value,) + (99,) * (3 - field) for value in values)


def cases():
    a, b, c, d = _fields(0)
    # The label is also a signed arithmetic factor.
    rows = ((2, 3, 1, 4), (-2, -3, 1, 4), (0, 0, 7, 0),
            (2, -3, 1, -4), (-2, 3, 1, -4))
    yield "quartet", (rows,), (), 3, ("-", ("*", a, b), ("*", c, d))

    rows = ((1, 2, 3, 4), (1, 7, 3, 9), (6, 2, 8, 4), (1, 2, 8, 9))
    tables = (rows, _keys(3, 1, 1), _keys(2, 2), _keys(1, 3, 3, 3), _keys(0, 4))
    edges = tuple((0, k, "==", 3 - k) for k in range(4))
    yield "fork", tables, edges, 0, ("*", ("+", a, c), ("-", b, d))

    # Every row misses a different condition. Any three can hold together.
    rows = tuple(tuple(0 if i == j else 1 for j in range(4)) for i in range(4))
    tables = (rows, _keys(1, 0), _keys(2, 0), _keys(3, 1), _keys(0, 1))
    edges = ((0, 0, "!=", 1), (0, 1, ">", 2), (0, 2, ">=", 3), (0, 3, "==", 0))
    yield "blocked", tables, edges, 2, ("+", 1, ("*", ("*", a, b), ("*", c, d)))

    rows = ((1, 0, 1, 0), (1, 1, 0, 1), (2, -1, -1, 2))
    tables = (rows, _keys(0, 1, 2, 2), _keys(1, 0, 1, 1),
              _keys(2, 0, 1, -1), _keys(3, 0, 1))
    edges = tuple((0, k, op, k) for k, op in enumerate(("<", "<=", ">", ">=")))
    yield "thresholds", tables, edges, 0, ("*", ("+", a, b), ("+", c, d))

    # An internal table uses one incoming key and three outgoing keys.
    u, v, x, y = _fields(1)
    roots = ((-3, 7, 0, 0), (5, 8, 0, 0), (-3, 7, 0, 0))
    middle = ((2, 3, 7, 1), (-2, 3, 7, 1), (4, 4, 8, 2))
    tables = (roots, middle, _keys(0, 0), _keys(1, 3), _keys(2, 2))
    edges = ((0, 1, "==", 2), (1, 0, "!=", 0), (1, 1, ">=", 1), (1, 3, "<=", 2))
    yield "middle", tables, edges, 0, ("*", ("*", u, v), ("-", x, y))

    m = 1_000_000
    high = ((m, -m, m, -m), (-m, m, -m, m))
    tables = (((1, -1, 9, 0),) * 2, _keys(1, 1, -1, 2), _keys(0, 1),
              _keys(0, -1), high, _keys(1, -m), _keys(0, m), _keys(2, -m))
    edges = ((0, 0, "*", 1), (0, 0, "==", 0), (0, 1, "==", 0), (0, 0, "<", 0),
             (4, 1, "==", 1), (4, 2, ">=", 0), (4, 3, "<=", 2))
    u, v, x, y = _fields(4)
    yield "extremes", tables, edges, 2, ("*", ("col", 1, 1), ("*", ("*", u, v), ("*", x, y)))

    rows = ((1, 2, 3, 4), (1, -2, 3, -4), (-1, 2, -3, 4))
    tables = (rows,) + tuple(_keys(k, 0, val) for k, val in enumerate((1, -2, 3, -4)))
    edges = tuple((0, k, "!=", k) for k in range(4))
    blend = ("+", ("+", a, b), ("+", c, d))
    yield "cube", tables, edges, 1, ("*", blend, ("*", blend, blend))

    # Each leaf has both a key and a separate payload in the formula.
    rows = ((1, 2, 3, 4), (1, 2, 4, 3), (1, 2, 3, 4))
    tables = (rows, ((1, -1, 0, 0), (1, 0, 0, 0)), ((0, 2, 4, 0),),
              ((0, 0, 3, 1), (0, 0, 4, 1)), ((3, 0, 0, 4), (6, 0, 0, 3)))
    edges = tuple((0, k, "==", k) for k in range(4))
    gaps = tuple(("-", field, ("col", k + 1, (k + 1) % 4))
                 for k, field in enumerate(_fields(0)))
    yield "payload", tables, edges, 0, ("*", ("*", gaps[0], gaps[1]), ("*", gaps[2], gaps[3]))
