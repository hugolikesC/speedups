"""Independent, deterministic checks of the ungrouped result."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("==", "!=", "<", "<=", ">", ">=", "*")


def col(i, k):
    return ("col", i, k)


def matches(x, op, y):
    if op == "==":
        return x == y
    if op == "!=":
        return x != y
    if op == "<":
        return x < y
    if op == "<=":
        return x <= y
    if op == ">":
        return x > y
    if op == ">=":
        return x >= y
    assert op == "*"
    return True


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left, right = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def oracle(tables, edges, expr):
    total = 0
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not matches(rows[p][a], op, rows[i][b]):
                break
        else:
            total += evaluate(expr, rows)
    return total


def check(tables, edges, expr):
    answer = solve(tables, edges, expr)
    want = oracle(tables, edges, expr)
    assert type(answer) is int and answer == want, (tables, edges, expr, want, answer)


def relations():
    # Swapping the two inputs exercises both directions of every comparison
    # and both ways of constructing ranks, including uniform and disjoint keys.
    pools = (
        ((0, 3, 2, -7), (0, 3, 2, -7), (0, 7, -4, 9)),
        ((-3, 1, -2, 3), (4, -1, 2, 7), (-3, 1, 2, -9)),
        ((4, 9, 5, 2), (-3, -5, -3, 8), (0, 4, 8, -2), (1, 4, 8, 2)),
        ((1000000, 7, -8, 4),),
    )
    x, u, y, v = col(0, 1), col(0, 2), col(1, 1), col(1, 2)
    formulas = (
        1, ("*", x, y), ("-", ("*", x, y), ("*", u, v)),
        ("+", ("*", y, y), ("-", v, 2)),
        ("+", ("*", x, x), ("-", u, 2)),
    )
    for op, left, right, expr in product(OPS, pools, pools, formulas):
        check((left, right), ((0, 0, op, 0),), expr)


def random_trials():
    rng = Random(486201)
    for trial in range(640):
        n = rng.randrange(1, 9)
        tables = []
        for i in range(n):
            size = rng.randint(1, 3 if n <= 5 else 2)
            rows = [tuple(rng.randint(-3, 3) for _ in range(4)) for _ in range(size)]
            if size > 1 and rng.randrange(4) == 0:
                rows[-1] = rows[0]
            tables.append(tuple(rows))
        if trial % 19 == 0:
            tables[rng.randrange(n)] = ()
        edges = tuple((rng.randrange(i), rng.randrange(4), rng.choice(OPS), rng.randrange(4))
                      for i in range(1, n))

        def formula(depth):
            if depth and rng.randrange(5):
                left = formula(depth - 1)
                right = left if rng.randrange(7) == 0 else formula(depth - 1)
                return (rng.choice(("+", "-", "*", "*")), left, right)
            if rng.randrange(5):
                return col(rng.randrange(n), rng.randrange(4))
            return rng.choice((-1000000, -1, 0, 2, 1000000))

        check(tuple(tables), edges, formula(3))


def boundaries():
    rows = ((-2, -1000000, 3, -1), (1, 1000000, -3, 7))
    for expr in (0, 1, -1000000, col(0, 0), ("-", col(0, 1), col(0, 1))):
        check(((),), (), expr)
        check((rows,), (), expr)

    def power(k):
        if k == 1:
            return col(0, 1)
        return ("*", power(k // 2), power(k - k // 2))

    check((rows,), (), power(48))
    expr = col(0, 0)
    for _ in range(31):
        expr = ("-", col(1, 1), expr)
    check((rows, rows), ((0, 2, "!=", 2),), expr)

    factors = [("+", col(i, 1), col((i + 1) % 6, 2)) for i in range(6)]
    expr = factors[0]
    for factor in factors[1:]:
        expr = ("*", expr, factor)
    edges = ((0, 0, "<=", 0), (0, 2, "!=", 2), (1, 3, "*", 0),
             (3, 0, "==", 0), (1, 0, ">", 0))
    check((rows,) * 6, edges, expr)

    # One zero projection must not discard the other signed term.
    check((rows,) * 3, ((0, 2, "*", 2), (1, 0, "==", 0)),
          ("+", col(0, 1), col(2, 3)))

    # Three distinct monomials at the far end make reversing every edge
    # favorable. The five ancestors each need just their unweighted counts.
    levels = ((0, 2, 1, 2), (1, -1, 5, 2), (2, 3, -2, 5))
    edges = ((0, 0, "<", 0), (1, 0, ">=", 0), (2, 0, "!=", 0),
             (3, 0, "==", 0), (4, 0, ">", 0))
    check((levels,) * 6, edges,
          ("+", ("*", col(5, 1), col(5, 1)), ("-", col(5, 2), col(5, 3))))

    # A whole signed child sum can vanish despite a nonempty equality join.
    tied = ((7, 1, 4, 9), (7, -1, 2, 3))
    check((tied, tied), ((0, 0, "==", 0),),
          ("+", ("*", col(0, 2), col(1, 1)), col(0, 3)))


def large():
    n = 16384
    table = ((0, -1000000, -1000000, 4), (1, 1000000, 1000000, 4)) * (n // 2)
    tables = (table,) * 8
    expr = ("*", ("*", col(0, 1), col(0, 2)),
            ("+", ("*", col(4, 1), col(5, 1)), col(7, 3)))
    # The first two factors share a row. The cross term cancels only for
    # independent choices, even though all tables reference the same tuple.
    independent = tuple((i - 1, 0, "*", 0) for i in range(1, 8))
    answer = solve(tables, independent, expr)
    assert type(answer) is int and answer == n**8 * 10**12 * 4
    linked = tuple((i - 1, 0, "==", 0) for i in range(1, 8))
    answer = solve(tables, linked, expr)
    assert type(answer) is int and answer == 2 * (n // 2)**8 * 10**12 * (10**12 + 4)


if __name__ == "__main__":
    relations()
    random_trials()
    boundaries()
    large()
