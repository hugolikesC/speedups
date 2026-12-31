"""Independent small-product oracle and exact analytical checks."""

import sys
from itertools import product
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


LIMIT = 1_000_000
RELATIONS = ("==", "!=", "<", "<=", ">", ">=", "*")


def accepted(x, op, y):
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


def verify(tables, edges, expr, expected=None):
    if expected is None:
        expected = 0
        for rows in product(*tables):
            for i, (p, a, op, b) in enumerate(edges, 1):
                if not accepted(rows[p][a], op, rows[i][b]):
                    break
            else:
                expected += evaluate(expr, rows)
    actual = solve(tables, edges, expr)
    assert type(actual) is int and actual == expected, (
        tuple(t[:8] for t in tables), edges, expr, actual, expected)


def boundaries():
    # Reverse domain sizes, switch the comparison fields and mix tied keys
    # with keys inside, outside and between the other side's thresholds.
    domains = ((-8, -3, -3, 0, 1, 2, 9), (0, -3, 0), (-1, 1),
               (3, 3), (-8, -8), (12,), (0,), ())
    u, v = ("col", 0, 2), ("col", 1, 3)
    cross = ("*", u, v)
    gap = ("-", u, v)
    quadratic = ("*", gap, gap)
    for op in RELATIONS:
        edge = ((0, 3, op, 0),)
        for xs, ys in product(domains, repeat=2):
            a = tuple((1, x, j - 2, x) for j, x in enumerate(xs))
            b = tuple((y, 2, 3, 1 - j) for j, y in enumerate(ys))
            for expr in (1, cross, quadratic):
                verify((a, b), edge, expr)

    # Total child weight zero need not imply zero weight for each parent.
    a = ((0, 1, 2, 1), (1, 2, 3, 1))
    b = ((0, 0, 0, 5), (1, 0, 0, -5))
    verify((a, b), ((0, 0, "==", 0),), cross, -5)
    verify((a, b), ((0, 0, "!=", 0),), cross, 5)
    verify((a, b), ((0, 0, "!=", 0),), ("+", cross, v), 5)
    verify((a, b), ((0, 0, "==", 0),), ("-", cross, ("*", v, u)), 0)
    verify((a,), (), ("col", 0, 2), 5)
    verify((b,), (), -7, -14)
    verify(((),), (), -1, 0)


def forest():
    # Interleaved components and unused physical duplicates.
    r = ((-1, 2, -4, 2), (0, 1, 3, 0), (0, 1, 3, 0), (3, -1, 2, -2))
    tables = (r, r[:3], r, r[:2], r, r[1:3], r[:2], r[2:])
    edges = ((0, 0, "*", 1), (0, 1, "<=", 2), (1, 1, "!=", 3),
             (3, 3, ">=", 3), (2, 1, "==", 1), (0, 3, "*", 0), (2, 0, "<", 2))
    x = [("col", i, (i + 2) % 4) for i in range(8)]
    expr = ("+", x[0], x[1])
    for i in range(1, 6):
        expr = ("*", expr, ("-", x[i], x[i + 2]))
    # Exactly 64 additive terms before collecting powers.
    verify(tables, edges, expr)
    for value in (0, -3, x[0], ("*", x[2], x[7]), ("-", x[3], x[3])):
        verify(tables, edges, value)
    for i in range(8):
        verify(tables[:i] + ((),) + tables[i+1:], edges, expr, 0)
        verify(tables[:i] + (r[:1],) + tables[i+1:], edges, expr)

    # Singleton children constrain their parent before a sibling is visited.
    edges = ((0, 0, "<", 1), (0, 0, "==", 0), (1, 2, "!=", 0))
    verify((r, r, r[:1], r), edges, ("+", x[1], x[3]))
    verify((r, r, r[:1], r), edges, 1)


def shared_factors():
    # Two fixed streams, one constant scale and a varying child whose
    # projected powers are reused under different local factors.
    root = ((0, 4, 1, 8), (1, -1, 3, 6), (2, 2, 5, 3))
    signed = ((0, 5, 4, -2), (1, -5, 4, 2), (2, 0, 2, 0))
    step = ((1, 6, 0, 0), (1, -3, 2, 2))
    high = ((8, 1, 4, 3), (9, 1, 4, 3))
    varied = ((-1, 5, 3, -1), (1, 5, 1, 4), (0, -2, 1, 1), (0, 4, 0, 1))
    tables = (root, signed, step, high, varied)
    x, y, z, u, v = (("col", i, 1) for i in range(5))
    fixed = ("*", ("*", y, z), u)
    varied_part = ("*", ("+", x, 1), ("-", v, 2))
    for op in RELATIONS:
        edges = ((0, 0, "==", 0), (0, 0, "<=", 0), (0, 0, "<", 0), (0, 0, op, 0))
        verify(tables, edges, ("*", fixed, varied_part))
        verify(tables, edges, ("*", fixed, ("+", x, v)))

    # Nonempty matching rows whose signed weights cancel for every key.
    zero = ((0, 5, 0, 0), (0, -5, 0, 0), (1, 0, 0, 0))
    verify((root, zero), ((0, 0, "==", 0),), ("*", y, ("-", x, 3)), 0)


def random_case(seed):
    rng = Random(seed)
    n = rng.randint(1, 8)
    tables, edges = [], []
    values = (-LIMIT, -7, -1, 0, 0, 1, 4, LIMIT)
    for i in range(n):
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = "*" if seed % 11 == 0 else rng.choice(RELATIONS)
            edges.append((p, a, op, b))
        size = rng.randint(1, 4 if n <= 5 else 2)
        rows = []
        for j in range(size):
            if not j and seed % 2 == 0:
                row = [rng.randint(-5, 5) for _ in range(4)]
                if i and op != "*":
                    row[b] = tables[p][0][a] + {"<": 1, ">": -1, "!=": -1}.get(op, 0)
                rows.append(tuple(row))
            elif j and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(rng.choice(values) for _ in range(4)))
        tables.append(tuple(rows))
    if seed % 41 == 0:
        tables[rng.randrange(n)] = ()

    def build(depth):
        if not depth or rng.randrange(7) == 0:
            if rng.randrange(4) == 0:
                return rng.choice(values)
            return "col", rng.randrange(n), rng.randrange(4)
        a = build(depth - 1)
        b = build(depth - 1) if rng.randrange(4) else a
        return rng.choice(("+", "-", "*", "*")), a, b

    return tuple(tables), tuple(edges), build(3)


def analytical():
    n = 16_384
    m = LIMIT
    rows = ((-m, 1, 2, 0), (m, -3, 1, 0)) * (n // 2)
    cross = tuple((i, 0, "*", 0) for i in range(7))
    x, y = ("col", 0, 0), ("col", 1, 0)
    gap = ("-", x, y)
    corr = ("*", x, ("col", 0, 1))
    expr = ("*", ("+", ("*", gap, gap), corr), ("col", 2, 1))
    # E[gap²] = 2m², E[corr] = -2m and the last factor averages -1.
    verify((rows,) * 8, cross, expr, -(2*m*m - 2*m) * n**8)
    verify((rows,) * 8, cross, -m, -m * n**8)

    # Every strictly increasing sequence is a unique eight-element subset.
    keys = tuple((k, k, 1, 0) for k in range(64))
    chain = tuple((i, 0, "<", 0) for i in range(7))
    verify((keys,) * 8, chain, 1, comb(64, 8))
    verify((keys,) * 8, chain, ("col", 7, 0),
           sum(k * comb(k, 7) for k in range(7, 64)))

    def power(count):
        if count == 1:
            return x
        return "*", power(count // 2), power(count - count // 2)

    # Maximum node count and maximum expression depth on separate inputs.
    verify((rows[:2],), (), power(48), 2 * m**48)
    expr = x
    for _ in range(31):
        expr = ("-", 0, expr)
    verify((rows[:1],), (), expr, m)


def main():
    boundaries()
    forest()
    shared_factors()
    seen = set()
    for seed in range(1000):
        tables, edges, expr = random_case(seed)
        seen.update(edge[2] for edge in edges)
        verify(tables, edges, expr)
        verify(tuple(t[::-1] for t in tables), edges, expr)
    assert seen == set(RELATIONS)
    analytical()
    print("Passed 1000 random cases in both row orders, boundary and analytical checks.")


if __name__ == "__main__":
    main()
