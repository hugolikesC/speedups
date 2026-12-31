"""Independent scalar oracle and deterministic boundary examples."""

from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("==", "!=", "<", "<=", ">", ">=", "*")


def matches(x, op, y):
    if op == "*":
        return True
    if op == "==":
        return x == y
    if op == "!=":
        return x != y
    if op == "<":
        return x < y
    if op == ">":
        return x > y
    if op == "<=":
        return x <= y
    return x >= y


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    left = evaluate(a, rows)
    right = evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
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


def shape(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, left, right = expr
    n, d, t = shape(left)
    m, e, u = shape(right)
    return 1 + n + m, 1 + max(d, e), t * u if op == "*" else t + u


def check(tables, edges, expr):
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    assert prod(map(len, tables)) <= 4096
    expected = oracle(tables, edges, expr)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == expected, (edges, expr, result, expected)


def random_cases():
    rng = Random(523019)
    values = (-1_000_000, -7, -1, 0, 0, 1, 2, 3, 1_000_000)
    for trial in range(700):
        n = 1 + rng.randrange(8)
        tables = []
        budget = 160
        for _ in range(n):
            size = rng.randint(1, min(4, budget))
            budget //= size
            rows = []
            for _ in range(size):
                if rows and rng.randrange(3) == 0:
                    rows.append(rng.choice(rows))
                else:
                    rows.append(tuple(rng.choice(values) for _ in range(4)))
            rng.shuffle(rows)
            tables.append(tuple(rows))
        if trial % 23 == 0:
            tables[rng.randrange(n)] = ()
        edges = tuple((rng.randrange(i), rng.randrange(4), rng.choice(OPS), rng.randrange(4))
                      for i in range(1, n))

        def expression(depth):
            if not depth or rng.randrange(5) == 0:
                if rng.randrange(4) == 0:
                    return rng.choice(values)
                return "col", rng.randrange(n), rng.randrange(4)
            x = expression(depth - 1)
            y = x if rng.randrange(5) == 0 else expression(depth - 1)
            return rng.choice(("+", "-", "*")), x, y

        a = ("col", 0, rng.randrange(4))
        b = ("col", n - 1, rng.randrange(4))
        c = ("col", rng.randrange(n), rng.randrange(4))
        expr = expression(3)
        if trial % 7 == 0:
            expr = ("+", ("*", ("-", a, b), ("+", b, c)), 9)
        elif trial % 7 == 1:
            expr = ("-", ("+", ("*", a, b), c), ("*", b, a))
        elif trial % 7 == 2:
            expr = ("*", ("+", a, b), ("-", c, ("*", b, b)))
        check(tuple(tables), edges, expr)


def boundaries():
    a, b, c = ("col", 0, 1), ("col", 1, 1), ("col", 2, 1)
    d = ("col", 2, 2)
    samples = ((-2, 5, 2, 1), (0, -3, 1, 2), (0, 3, 1, 2), (2, 9, -5, 3))
    alt = ((0, 3, -2, 1), (3, 4, -6, 1), (-2, -2, 1, 1), (0, 3, -2, 1))
    mixed = ("+", ("*", ("+", a, b), ("-", c, 2)), ("*", d, b))
    for first, second in product(OPS, repeat=2):
        for parent in (0, 1):
            edges = ((0, 0, first, 0), (parent, 0, second, 0))
            for expr in (mixed, -3, ("*", a, ("*", c, c))):
                check((samples, alt, samples), edges, expr)

    # Wide, changing and repeated projections exercise both inequality plans.
    tail = tuple((i - 12, i % 4 - 2, -i, i) for i in range(28))
    wide = samples * 16 + tail
    distinct = tuple((i - 50, i, 4 - i, -i) for i in range(99))
    for op in OPS:
        edge = ((0, 0, op, 0),)
        for tables in ((samples, wide), (wide, alt), (alt, distinct), (distinct, samples)):
            for expr in (1, b, ("*", a, b), ("+", ("-", a, b), ("*", a, b))):
                check(tables, edge, expr)
        for rows in (samples, alt):
            check((rows, wide, alt), ((0, 0, op, 0), (1, 2, op, 0)), mixed)
        check((samples, ()), edge, -7)
        check((samples[:1], alt), edge, a)
        check((samples, alt[:1]), edge, b)
        check((samples, alt), edge, ("-", ("*", a, b), ("*", b, a)))

    # A zero sum over child keys can still contribute through a filter.
    signs = ((0, 11, 0, 0), (1, -11, 0, 0))
    check((alt, signs), ((0, 0, "==", 0),), b)
    check((alt, signs), ((0, 0, "!=", 0),), b)
    check((signs, samples, alt), ((0, 1, "*", 2), (1, 0, "<", 0)),
          ("+", ("*", a, c), ("*", b, c)))
    # The two independent projections cancel before the final component.
    check((signs, signs, alt), ((0, 0, "*", 1), (0, 0, "*", 1)),
          ("-", ("*", ("+", a, 1), c), ("*", ("+", b, 1), c)))

    # Repeated subexpressions and upper bounds of the expression grammar.
    pair = ("-", a, b)
    power = pair
    for _ in range(5):
        power = ("*", power, pair)
    assert shape(power)[2] == 64
    check((samples, alt), ((0, 0, "<=", 0),), power)
    leaves = [a, b, 1, c] * 12
    while len(leaves) > 1:
        leaves = [("+", x, y) for x, y in zip(leaves[::2], leaves[1::2])] + leaves[len(leaves) // 2 * 2:]
    assert shape(leaves[0])[0] == 95
    check((samples, alt, samples), ((0, 1, ">", 0), (1, 1, "*", 0)), leaves[0])
    deep = a
    for _ in range(31):
        deep = ("*", -2, deep)
    assert shape(deep)[1] == 32
    check((alt,), (), deep)


def direction_changes():
    # Original tree branches at zero. A common factor at zero and terms
    # varying only below table two move the sum past two directional edges.
    root = tuple((i, i % 3 - 1, i % 5 - 2, i % 4) for i in range(68))
    branch = ((1, 2, 0, -1), (-1, -2, 2, 1))
    side = ((2, -5, 0, 0), (0, 0, 2, 1), (1, 4, -1, 0))
    tables = (root, branch, branch, side, branch)
    x, y, z = ("col", 0, 1), ("col", 2, 1), ("col", 4, 2)
    all_fields = ("+", ("*", x, ("col", 0, 0)), ("-", ("col", 0, 2), ("col", 0, 3)))
    for i, op in enumerate(OPS):
        edges = ((0, 2, op, 0), (1, 2, OPS[(i + 2) % 6], 3),
                 (0, 3, "!=", 2), (2, 1, ">=", 3))
        check(tables, edges, ("*", x, ("+", y, z)))
        check(tables, edges, ("-", 5, ("*", y, z)))
        check(tables, edges, z)
        check((branch * 34, branch, branch, side, branch), edges, ("*", all_fields, z))


def large_bound():
    n = 16_384
    m = 1_000_000
    tables = tuple(((i, -3, 2, m), (i, 1, 6, m)) * (n // 2) for i in range(8))
    x, y = ("col", 0, 1), ("col", 0, 2)
    v, w, z = ("col", 1, 1), ("col", 2, 2), ("col", 7, 1)
    expr = ("+", ("*", ("+", ("*", x, y), ("*", v, w)), ("-", z, 1)),
            ("*", ("col", 3, 3), ("col", 4, 3)))
    # Same-row products average zero. Separate v and w average -1 and 4.
    # The last factor averages -2. Both edge sets admit every selection.
    expected = (8 + m * m) * n**8
    for relation in ("*", "<"):
        edges = tuple((i, 0, relation, 0) for i in range(7))
        result = solve(tables, edges, expr)
        assert type(result) is int and result == expected


if __name__ == "__main__":
    random_cases()
    boundaries()
    direction_changes()
    large_bound()
    print("Passed 700 random trees, targeted boundaries and two full-size analytic cases")
