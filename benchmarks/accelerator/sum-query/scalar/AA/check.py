"""Small independent oracle and analytic checks for scalar table queries."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("==", "!=", "<", "<=", ">", ">=", "*")
REVERSE = ("==", "!=", ">", ">=", "<", "<=", "*")


def holds(x, op, y):
    if op == "<":
        return x < y
    if op == "<=":
        return x <= y
    if op == ">":
        return x > y
    if op == ">=":
        return x >= y
    if op == "==":
        return x == y
    if op == "!=":
        return x != y
    assert op == "*"
    return True


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    a = evaluate(x, rows)
    b = evaluate(y, rows)
    if op == "-":
        return a - b
    if op == "+":
        return a + b
    assert op == "*"
    return a * b


def brute(tables, edges, expr):
    total = 0
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not holds(rows[p][a], op, rows[i][b]):
                break
        else:
            total += evaluate(expr, rows)
    return total


def shape(expr, n):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 1
    op, x, y = expr
    if op == "col":
        assert 0 <= x < n and 0 <= y < 4
        return 1, 1, 1
    assert op in ("+", "*", "-")
    a, b, c = shape(x, n)
    d, e, f = shape(y, n)
    return a + d + 1, 1 + max(b, e), c * f if op == "*" else c + f


def check(tables, edges, expr, expected=None):
    assert 1 <= len(tables) <= 8 and len(tables) == len(edges) + 1
    for i, (p, a, op, b) in enumerate(edges, 1):
        assert 0 <= p < i and op in OPS and 0 <= a < 4 and 0 <= b < 4
    n, depth, terms = shape(expr, len(tables))
    assert n <= 95 and depth <= 32 and terms <= 64
    reference = brute(tables, edges, expr)
    if expected is not None:
        assert reference == expected, (reference, expected)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == reference, (tables, edges, expr, reference, result)
    return result


def endpoints():
    # Both strict and inclusive cuts touch duplicate keys and the extrema.
    left = ((0, -3, 3, -5), (0, 0, 1, 2), (0, 0, 4, 6), (0, 2, 4, 3), (0, 5, 1, 0))
    right = ((0, 3, 0, 0), (0, -3, 0, 0), (2, 5, 0, 0), (-3, 7, 0, 0))
    x, y = ("col", 0, 3), ("col", 1, 1)
    u, v = ("col", 1, 3), ("col", 0, 1)
    for op, rev in zip(OPS, REVERSE):
        for p, q in ((left, right), (left[:2], right), (left, right[:2]),
                     (left[1:2], right), (left, right[-1:]), (left[:1], right[-1:])):
            edge = ((0, 1, op, 0),)
            back = ((0, 0, rev, 1),)
            for first, second in (
                (1, 1), (x, u), (y, v), (("*", x, y), ("*", u, v)),
                (("-", x, y), ("-", u, v)),
                (("*", ("+", x, 2), ("-", y, 3)), ("*", ("+", u, 2), ("-", v, 3))),
                (("*", ("+", x, y), ("+", x, y)), ("*", ("+", u, v), ("+", u, v))),
            ):
                answer = check((p, q), edge, first)
                check((q, p), back, second, answer)


def special_cases():
    # The first two child scores cancel. Their count and squares do not.
    parent = ((1, 2, 3, 9), (2, 4, 8, 0), (2, 4, 8, 0))
    child = ((1, 5, 3, 0), (1, -5, 6, 0), (2, 0, 2, 0))
    x, y = ("col", 0, 1), ("col", 1, 1)
    edge = ((0, 0, "==", 0),)
    check((parent, child), edge, ("*", x, y), 0)
    check((parent, child), edge, ("+", x, ("*", y, y)), 62)
    check((parent, child), edge, ("-", ("*", x, y), ("*", y, x)), 0)
    check((parent, child), edge, -3, -12)
    check((parent, child), ((0, 2, "<", 3),), x, 0)
    check((parent, child), edge, ("-", x, x), 0)

    # Interleaved trees. One projection is shared by both terms, and
    # different children can remove different parent positions.
    tables = (parent, child, child, parent, child, parent, child)
    links = ((0, 1, ">", 3), (0, 0, "==", 0), (1, 0, "*", 0),
             (1, 2, "!=", 2), (3, 2, "<=", 2), (0, 2, ">=", 2))
    polynomial = ("*", ("+", x, ("col", 2, 2)),
                  ("*", ("col", 4, 1), ("-", ("col", 5, 2), ("col", 6, 2))))
    check(tables, links, polynomial)
    for i in range(len(tables)):
        check(tables[:i] + ((),) + tables[i + 1:], links, polynomial, 0)
    check(((),), (), 7, 0)
    check((parent,), (), ("*", x, x), 36)

    # One signed branch cancels for key 0. The other two each miss a
    # different parent. The two survivors contribute -36 and -100.
    root = ((10, 50, 0, 4), (20, 40, 1, 5), (30, 30, 2, 6),
            (40, 20, 3, 7), (50, 10, 4, -2))
    a = ((10, 99, 0, 0), (20, 77, 0, 0), (40, 2, 0, 0), (50, -3, 0, 0))
    b = ((50, 0, 99, 0), (30, 0, 17, 0), (20, 0, 5, 0), (10, 0, 8, 0))
    f = ((0, 3, 0, 0), (0, -3, 0, 0), (1, 1, 0, 0),
         (2, 1, 0, 0), (3, -2, 0, 0), (4, 4, 0, 0))
    edges = ((0, 0, "==", 0), (0, 1, "==", 0), (0, 2, "==", 0))
    expr = ("*", ("col", 3, 1), ("*", ("+", ("col", 0, 3), y), ("-", ("col", 2, 2), 3)))
    check((root, a, b, f), edges, expr, -136)
    check((root * 4, a, b, f), edges, expr, -544)
    check((root, a, b[:-1], f), edges, expr, -36)

    # A common factor survives two rounds of independent term merging.
    free = ((0, 1, "*", 1), (1, 0, "*", 0))
    check((parent, child, root), free, ("*", x, ("-", y, ("col", 2, 3))), -600)

    # Full expression limits and large signed powers.
    p = ("col", 0, 3)
    for _ in range(31):
        p = ("*", p, ("col", 0, 3))
    check((((0, 0, 0, -1000000), (0, 0, 0, 1)),), (), p, 1000000**32 + 1)
    factors = [("+", ("col", i, 0), ("col", i, 1)) for i in range(6)]
    factors.extend(("col", i % 8, 2) for i in range(36))
    while len(factors) > 1:
        half = len(factors) // 2
        factors = [("*", a, b) for a, b in zip(factors[:half], factors[half:])] + factors[2 * half:]
    expr = factors[0]
    assert shape(expr, 8)[::2] == (95, 64)
    rows = ((2, 1, -3, 0), (3, 5, 2, 0))
    check((rows,) * 8, tuple((i // 2, 0, "<=", 0) for i in range(1, 8)), expr)


def random_cases():
    rnd = Random(738021)

    def tree(n, depth):
        if not depth or rnd.randrange(5) == 0:
            if rnd.randrange(4) == 0:
                return rnd.randint(-3, 3)
            return ("col", rnd.randrange(n), rnd.randrange(4))
        a = tree(n, depth - 1)
        b = a if rnd.randrange(7) == 0 else tree(n, depth - 1)
        return (rnd.choice(("+", "-", "*")), a, b)

    for trial in range(1100):
        n = rnd.randint(1, 8)
        tables = []
        edges = []
        capacity = 256
        for i in range(n):
            size = rnd.randint(1, min(4, capacity))
            capacity //= size
            rows = tuple(tuple(rnd.randint(-2, 2) for _ in range(4)) for _ in range(size))
            if rnd.randrange(5) == 0:
                rows = rows[:1] * size
            if i:
                parent = rnd.randrange(i)
                a, b = rnd.randrange(4), rnd.randrange(4)
                op = rnd.choice(OPS)
                if trial % 8 == 0:
                    op = "*"
                elif trial % 2:
                    # Plant a complete matching selection on every odd trial.
                    op = rnd.choice([o for o in OPS if holds(tables[parent][0][a], o, rows[0][b])])
                edges.append((parent, a, op, b))
            tables.append(rows)
        if trial % 26 == 0:
            tables[rnd.randrange(n)] = ()
        expr = tree(n, rnd.randint(0, 3))
        if trial % 11 == 0:
            x = ("col", rnd.randrange(n), rnd.randrange(4))
            expr = ("-", ("*", expr, x), ("*", x, x))
        check(tuple(tables), tuple(edges), expr)


def large_bound():
    # Independent choices. The within-row product averages (-6 - 20) / 2.
    n = 16384
    table = ((-3, 2, 1000000, -1000000), (4, -5, 1000000, -1000000)) * (n // 2)
    expr = ("+", ("*", ("col", 0, 0), ("col", 0, 1)),
            ("*", ("col", 7, 2), ("col", 3, 3)))
    result = solve((table,) * 8, ((0, 0, "*", 1),) * 7, expr)
    assert type(result) is int and result == (-13 - 1000000**2) * n**8

    # A connected tree in which two independent key groups survive.
    block = ((0, 3, 0, 0), (1, -2, 0, 0)) * 64
    links = tuple((i // 2, 0, "==", 0) for i in range(1, 8))
    expr = ("+", ("col", 0, 1), ("*", ("col", 4, 1), ("col", 7, 1)))
    result = solve((block,) * 8, links, expr)
    assert type(result) is int and result == (3 + 9 - 2 + 4) * 64**8


if __name__ == "__main__":
    endpoints()
    special_cases()
    random_cases()
    large_bound()
