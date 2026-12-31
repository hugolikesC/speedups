"""Small Cartesian oracle and separate exact checks of very large joins."""

import sys
from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


PREDICATES = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne, "*": None}
OPS = tuple(PREDICATES)


def evaluate(expr, selected):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return selected[a][b]
    left = evaluate(a, selected)
    right = evaluate(b, selected)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def oracle(tables, edges, group, expr):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    result = {}
    for selected in product(*tables):
        for i, (parent, a, op, b) in enumerate(edges, 1):
            predicate = PREDICATES[op]
            if predicate and not predicate(selected[parent][a], selected[i][b]):
                break
        else:
            label = selected[0][group]
            count, total = result.get(label, (0, 0))
            result[label] = count + 1, total + evaluate(expr, selected)
    return tuple((g, *result[g]) for g in sorted(result))


def check(tables, edges, group, expr, expected=None):
    if expected is None:
        expected = oracle(tables, edges, group, expr)
    answer = solve(tables, edges, group, expr)
    assert type(answer) is tuple and answer == expected, (edges, group, expr, expected, answer)
    for row in answer:
        assert type(row) is tuple and len(row) == 3 and row[1] > 0
        assert all(type(x) is int for x in row)
    return answer


def orientation():
    p = ((10, 2, 5, 1), (20, -2, 4, 2), (-3, 0, 8, -1))
    q = ((7, 2, 1, -2), (-5, 7, -1, 0), (5, 4, 1, 0), (4, 8, 1, 2))
    counts = {"==": (1, 2, 1), "<": (3, 1, 0), "<=": (4, 3, 1),
              ">": (0, 1, 3), ">=": (1, 3, 4), "!=": (3, 2, 3), "*": (4, 4, 4)}
    x, y = ("col", 1, 0), ("col", 0, 2)
    expr = ("*", ("-", y, x), ("+", x, y))
    for op in OPS:
        edges = ((0, 1, op, 3),)
        answer = check((p, q), edges, 1, expr)
        assert tuple((g, n) for g, n, _ in answer) == tuple(
            (g, n) for g, n in zip((-2, 0, 2), counts[op]) if n)
        check(((p[2],) * 2, q), edges, 1, expr)
        check((p, q[1:3]), edges, 1, x)
        check((p, ((7, 0, 1, -1), (6, 0, -1, 1))), edges, 0, expr)
        for one in p:
            for other in q:
                check(((one,), (other,)), edges, 0, expr)

    assert check((p, q), ((0, 1, "==", 3),), 1, x) == (
        (-2, 1, 7), (0, 2, 0), (2, 1, 4)
    )


def gaps_and_projection_reuse():
    # Vary which side is shorter and force both ties and missing cutoffs.
    wide = (-1_000_000, -17, -8, -5, -4, -1, 0, 3, 4, 9, 41, 1_000_000)
    narrow = (-8, 0, 4)
    a, b, c, d = (("col", 0, j) for j in range(4))
    u, v, w, x = (("col", 1, j) for j in range(4))
    first = ("+", ("-", a, b), ("+", c, d))
    second = ("-", ("+", u, v), ("-", w, x))
    expr = ("+", ("*", first, second), ("-", ("*", first, -7), 5))
    options = ((wide, narrow), (narrow, wide), (wide, wide), (wide, narrow * 6))
    for left, right in options:
        p = tuple((k, i % 5 - 2, 1 - i, 2) for i, k in enumerate(left))
        q = tuple((2 * i, i % 3, k, (-1)**i) for i, k in enumerate(right))
        extra = ((1, 0, -2, 4), (3, 0, 4, 1), (-1, 2, 8, 0))
        for op in OPS:
            edge = (0, 0, op, 2)
            check((p, q), (edge,), 1, expr)
            check((p, q, extra), (edge, (1, 1, "==", 1)), 1,
                  ("*", expr, ("col", 2, 0)))


def extremes():
    a = ((1, 2, 3, -4), (-1, -2, 3, 4))
    x = ("col", 0, 0)
    check((a,), (), 2, ("*", x, ("col", 0, 1)), ((3, 2, 4),))
    check((a,), (), 2, ("-", x, x), ((3, 2, 0),))
    check((a,), (), 0, 0)
    for i in range(3):
        tables = (a,) * i + ((),) + (a,) * (2 - i)
        check(tables, ((0, 0, "*", 1), (1, 1, ">", 2)), 2, -3)
    deep = x
    for _ in range(31):
        deep = ("-", 1, deep)
    check((a,), (), 0, deep)
    x7 = ("col", 7, 3)
    powers = [x7] * 48
    while len(powers) > 1:
        end = len(powers) - len(powers) % 2
        powers = [("*", powers[i], powers[i + 1]) for i in range(0, end, 2)] + powers[end:]
    t = ((0, 0, 1, -1_000_000), (0, 0, 1, 1_000_000))
    independent = tuple((i, 2, "*", 1) for i in range(7))
    check((a,) * 7 + (t,), independent, 2, powers[0])
    # Six binary sums multiply to exactly 64 distributed terms.
    poly = 1
    for i in range(1, 7):
        poly = ("*", poly, ("+", ("col", i, 0), ("col", i - 1, 3)))
    check((a,) * 8, independent, 0, poly)

    # At each label, half the first child rows and all six other tables match.
    root = ((-17, -2, 7, 0), (11, 2, 7, -1)) * 512
    tables = (root, root)
    for key in (3, 2, -3, -2, 0):
        tables += (((1, key, 0, 0),) * 1024,)
    tables += (t * 512,)
    edges = tuple((0, 1, op, 1) for op in OPS)
    expr = ("+", ("*", ("col", 0, 3), ("*", x7, x7)), ("*", ("col", 6, 0), x7))
    ways = 512**2 * 1024**6
    check(tables, edges, 0, expr, ((-17, ways, 0), (11, ways, -ways * 10**12)))
    check((root,) * 8, independent, 2, -3, ((7, 2**80, -3 * 2**80),))


def random_expr(rng, cols, depth, budget):
    if depth == 0 or rng.randrange(5) == 0:
        return rng.choice(cols) if rng.randrange(4) else rng.choice((-3, -1, 0, 1, 4))
    if budget == 1 or rng.randrange(2):
        op = "*"
        a = rng.randint(1, min(4, budget))
        b = budget // a
    else:
        op = rng.choice(("+", "-"))
        a = rng.randint(1, budget - 1)
        b = budget - a
    return (op, random_expr(rng, cols, depth - 1, a),
            random_expr(rng, cols, depth - 1, b))


def random_case(seed):
    rng = Random(seed)
    n = rng.randint(1, 6)
    tables = [[[rng.randint(-3, 3) for _ in range(4)]
               for _ in range(rng.randint(1, 3))] for _ in range(n)]
    edges = []
    for i in range(1, n):
        p = rng.randrange(i)
        a, b = rng.randrange(4), rng.randrange(4)
        op = OPS[(seed + i) % len(OPS)]
        edges.append((p, a, op, b))
        if seed % 3:
            # Plant one solution without constraining any later rows.
            offset = {"<": 1, ">": -1, "!=": 2}.get(op, 0)
            tables[i][0][b] = tables[p][0][a] + offset
    for rows in tables:
        if len(rows) > 1 and rng.randrange(4) == 0:
            rows[-1] = rows[0][:]
        rng.shuffle(rows)
    if seed % 23 == 0:
        tables[rng.randrange(n)] = []
    cols = [("col", i, j) for i in range(n) for j in range(4)]
    expr = random_expr(rng, cols, 5, 64)
    return tuple(tuple(map(tuple, table)) for table in tables), tuple(edges), rng.randrange(4), expr


if __name__ == "__main__":
    orientation()
    gaps_and_projection_reuse()
    extremes()
    for trial in range(640):
        check(*random_case(trial))
