"""Independent tiny enumeration plus closed forms above the 64-bit limit."""

import os
import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import solve


PREDICATES = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne,
              "*": lambda x, y: True}
OPS = tuple(PREDICATES)


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = value(a, rows), value(b, rows)
    if op == "-":
        return x - y
    if op == "*":
        return x * y
    assert op == "+"
    return x + y


def brute(tables, edges, group, expr):
    assert prod(max(1, len(rows)) for rows in tables) <= 4096
    groups = {}
    for rows in product(*tables):
        for child, (p, a, op, b) in enumerate(edges, 1):
            if not PREDICATES[op](rows[p][a], rows[child][b]):
                break
        else:
            label = rows[0][group]
            groups.setdefault(label, []).append(value(expr, rows))
    return tuple((g, len(xs), sum(xs)) for g, xs in sorted(groups.items()))


def dimensions(expr, ntables):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    op, a, b = expr
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < ntables and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n, d, w = dimensions(a, ntables)
    m, e, v = dimensions(b, ntables)
    return 1 + n + m, 1 + max(d, e), w * v if op == "*" else w + v


def compare(tables, edges, group, expr, expected=None):
    n, depth, width = dimensions(expr, len(tables))
    assert n <= 95 and depth <= 32 and width <= 64
    assert 1 <= len(tables) == len(edges) + 1 <= 8 and 0 <= group < 4
    for child, (p, a, op, b) in enumerate(edges, 1):
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4 and op in OPS
    if expected is None:
        expected = brute(tables, edges, group, expr)
    actual = solve(tables, edges, group, expr)
    assert type(actual) is tuple
    assert all(type(row) is tuple and len(row) == 3 and row[1] > 0 and
               all(type(x) is int for x in row) for row in actual)
    assert actual == expected, (edges, group, expr, actual, expected)
    return actual


def orientation():
    parent = ((1, -7, 0, 9),)
    child = ((0, 2, 1, 0), (3, 7, 2, 0), (-2, -5, 3, 0), (0, -10, 4, 0))
    answers = {"==": (2, -8), "!=": (2, 2), "<": (1, 7), "<=": (3, -1),
               ">": (1, -5), ">=": (3, -13), "*": (4, -6)}
    for op, pair in answers.items():
        result = compare((parent, child), ((0, 2, op, 0),), 1, ("col", 1, 1))
        assert result == ((-7, *pair),)

    # A sorted middle table must retain its own connections to its children.
    top = ((-1, 7, 0, -5), (0, -3, 0, -5), (1, 7, 0, 5))
    bottom = ((-2, 0, 1, -9), (7, 0, 2, 4), (2, 0, 2, -1), (-1, 0, 4, 0))
    linear = ("-", ("*", 2, ("col", 1, 1)), ("col", 0, 3))
    second = ("+", ("col", 2, 3), ("*", -3, ("col", 2, 0)))
    for a, b in product(OPS, repeat=2):
        compare((top, child, bottom), ((0, 0, a, 0), (1, 2, b, 2)),
                1, ("*", linear, second))


def random_case(seed):
    rng = Random(seed)
    n = rng.randint(1, 5)
    pool = rng.choice(((-2, -1, 0, 1, 2), (0, 0, 1), (-1_000_000, 1_000_000), (3,)))
    empty = rng.randrange(n) if seed % 13 == 0 else -1
    tables = []
    for i in range(n):
        rows = []
        if i != empty:
            for _ in range(rng.randint(1, 4)):
                if rows and rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                else:
                    rows.append(tuple(rng.choice(pool) for _ in range(4)))
        tables.append(tuple(rows))
    edges = tuple((rng.randrange(i), rng.randrange(4), rng.choice(OPS), rng.randrange(4))
                  for i in range(1, n))

    def draw(leaves):
        if leaves == 1:
            if rng.randrange(6) == 0:
                return rng.choice((-5, -1, 0, 2, 7))
            return "col", rng.randrange(n), rng.randrange(4)
        if leaves % 2 == 0 and rng.randrange(7) == 0:
            half = draw(leaves // 2)
            return rng.choice(("*", "-")), half, half
        cut = rng.randint(1, leaves - 1)
        return rng.choice(("*", "*", "+", "-")), draw(cut), draw(leaves - cut)

    expr = draw(rng.randint(1, 11))
    if seed % 17 == 0:
        expr = rng.choice((0, -7, 1_000_000))
    elif seed % 17 == 1:
        expr = ("col", rng.randrange(n), rng.randrange(4))
    return tuple(tables), edges, rng.randrange(4), expr


def boundaries():
    x = ("col", 0, 0)
    rows = ((-1, 2, 3, 0), (1, 2, 3, 0), (1, 2, 3, 0))
    compare((rows,), (), 1, ("-", x, x), ((2, 3, 0),))
    compare((rows,), (), 0, ("*", x, x))
    compare((rows, ()), ((0, 0, "*", 3),), 1, 17, ())
    compare((rows, rows), ((0, 1, "!=", 1),), 0, x, ())
    compare((rows, rows), ((0, 0, "==", 0),), 0, ("-", x, ("col", 1, 0)))
    compare((rows, rows), ((0, 0, "*", 0),), 0, -123)

    # Highest supported exponent, at the last field of the eighth table.
    power = ("col", 7, 3)
    for _ in range(4):
        power = "*", power, power
    power = "*", power, ("*", power, power)
    tiny = tuple(((i, 1, i, -1000000), (1, 2, -i, 3)) for i in range(8))
    free = tuple((i, 0, "*", 0) for i in range(7))
    compare(tiny, free, 1, power)

    # Sixty-four terms, with local correlations on the diagonal.
    u, v = ("col", 0, 0), ("col", 0, 2)
    for i in range(1, 8):
        u = "+", u, ("col", i, 0)
        v = "-", v, ("col", i, 2)
    compare(tiny, free, 1, ("*", u, v))
    compare(tiny, tuple((0, 1, "<=", 1) for _ in range(7)), 2, ("*", u, v))


def projection_checks():
    # The middle row changes the lookup after a uniform sample. The two
    # equality buckets have identical sizes but different signed sums.
    root = ((0, 5, 4, -1),) * 64 + ((1, -9, 8, 0),) + ((0, 3, 5, 2),) * 64
    child = ((0, 1, 2, 7), (1, 1, -8, 3), (0, -4, 1, 3), (1, 0, 2, 4))
    expr = ("*", ("+", ("col", 0, 1), ("col", 0, 2)),
            ("-", ("*", 4, ("col", 1, 2)), ("*", 6, ("col", 1, 3))))
    for op in OPS:
        compare((root, child), ((0, 0, op, 0),), 0, expr)

    # Different parent keys, identical proper prefix. The absorbed child
    # still has a nonuniform descendant and the root has a second branch.
    root = ((1, 7, -3, 1), (2, 0, 2, 2), (3, 7, 4, 3))
    middle = ((5, 2, -2, 3), (0, 4, 1, 0), (-2, 0, 5, 1))
    edges = ((0, 0, ">", 0), (0, 3, "!=", 3), (1, 3, "==", 0))
    for col in (expr, 11, ("col", 2, 0), ("*", ("col", 3, 1), expr)):
        compare((root, middle, child, child), edges, 1, col)


def planted(seed):
    """A guaranteed complete choice with several other competing rows."""
    rng = Random(seed)
    edges = []
    keys = [rng.randint(-2, 2)]
    for i in range(1, 6):
        p = rng.randrange(i)
        op = rng.choice(OPS)
        delta = {"==": 0, "<": 1, "<=": 0, ">": -1, ">=": 0, "!=": 1, "*": 2}[op]
        keys.append(keys[p] + delta)
        edges.append((p, 0, op, 0))
    tables = []
    for key in keys:
        rows = [(key + offset, rng.randint(-8, 8), rng.randint(-4, 4), rng.choice((-2, 1)))
                for offset in (0, rng.choice((-1, 0, 1)))]
        rng.shuffle(rows)
        tables.append(tuple(rows))
    expr = 1
    for i in range(6):
        sign = rng.choice(("+", "-"))
        factor = (sign, ("col", i, 1), ("col", rng.randrange(6), 2))
        expr = "*", expr, factor
    result = compare(tuple(tables), tuple(edges), 3, expr)
    assert result


def large():
    # Every edge holds. Within each row the first and third fields multiply to -2.
    rows = ((2, 3, -1, 4), (-2, 3, 1, 4)) * 256
    tables = (rows,) * 8
    edges = ((0, 1, "==", 1), (1, 1, "<", 3), (0, 3, ">=", 3),
             (2, 3, ">", 1), (1, 1, "<=", 1), (3, 1, "!=", 3), (0, 0, "*", 0))
    count = 512**8
    assert count > 2**64
    expr = ("+", ("*", ("col", 0, 0), ("col", 0, 2)),
            ("*", ("col", 7, 3), ("col", 1, 1)))
    compare(tables, edges, 1, expr, ((3, count, 10 * count),))
    compare(tables, edges, 0, ("col", 4, 0), ((-2, count // 2, 0), (2, count // 2, 0)))
    compare(tables, edges, 1, -1_000_000, ((3, count, -1_000_000 * count),))


if __name__ == "__main__":
    orientation()
    boundaries()
    projection_checks()
    for seed in range(128):
        planted(seed)
    for seed in range(640):
        compare(*random_case(seed))
    large()
    print("Passed 640 random and 128 planted comparisons, plus focused checks.")
