"""Independent exact comparisons on tiny tables, plus closed-form checks."""

from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def value(node, choice):
    if type(node) is int:
        return node
    op, left, right = node
    if op == "col":
        return choice[left][right]
    x = value(left, choice)
    y = value(right, choice)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def size(node):
    if type(node) is int or node[0] == "col":
        return 1, 1, 1
    n, d, t = size(node[1])
    m, h, u = size(node[2])
    return 1 + n + m, 1 + max(d, h), t * u if node[0] == "*" else t + u


def compare(tables, expr, label):
    nodes, depth, terms = size(expr)
    assert nodes <= 127 and depth <= 32 and terms <= 256
    expected = sum(value(expr, choice) for choice in product(*tables))
    answer = solve(tables, expr)
    assert type(answer) is int and answer == expected, (label, expr, expected, answer)


def balanced(op, nodes):
    if len(nodes) == 1:
        return nodes[0]
    mid = len(nodes) // 2
    return op, balanced(op, nodes[:mid]), balanced(op, nodes[mid:])


def reversed_schema(expr, count):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return op, count - a - 1, 3 - b
    return op, reversed_schema(a, count), reversed_schema(b, count)


def random_expr(rng, tables, leaves, limit):
    if leaves == 1:
        if rng.randrange(6) == 0:
            return rng.randrange(-4, 5)
        return "col", rng.randrange(tables), rng.randrange(4)
    split = rng.randrange(1, leaves)
    op = "*" if limit == 1 else rng.choice(("+", "-", "*", "*"))
    if op == "*":
        a = rng.randint(1, min(16, limit))
        b = limit // a
    else:
        a = rng.randrange(1, limit)
        b = limit - a
    return (
        op,
        random_expr(rng, tables, split, a),
        random_expr(rng, tables, leaves - split, b),
    )


def random_checks():
    for seed in range(512):
        rng = Random(seed)
        n = rng.randint(1, 5)
        tables = []
        for i in range(n):
            rows = []
            for _ in range(rng.randint(1, 4)):
                x, y, z, w = (rng.randrange(-5, 6) for _ in range(4))
                if seed % 3 == 0:
                    z, w = x * y, x - y
                rows.append((x, y, z, w))
            if seed % 11 == 0:
                rows.append(rows[0])
            if seed % 41 == 0 and not i:
                rows.clear()
            tables.append(tuple(rows))
        expr = random_expr(rng, n, rng.randint(1, 30), 256)
        compare(tuple(tables), expr, seed)
        flipped = tuple(tuple(r[::-1] for r in t) for t in reversed(tables))
        compare(flipped, reversed_schema(expr, n), ("reversed", seed))


def hand_checks():
    x, y, z, w = (("col", 0, k) for k in range(4))
    pair = ((2, 3, -1, 7), (-2, -3, 4, -9))
    assert solve((pair,), ("*", x, y)) == 12
    assert solve((pair,), ("*", y, y)) == 18
    assert solve((pair,), ("-", ("*", x, y), ("*", y, x))) == 0
    assert solve((pair, ()), 41) == 0
    assert solve(((), pair), z) == 0
    assert solve((pair, pair, pair), -7) == -56
    assert solve((pair, pair * 7), w) == -28
    assert solve((pair * 3,), ("+", z, w)) == 3
    assert solve((pair,), ("*", x, ("+", x, 1))) == 8

    # Prefixes are sometimes both intermediate values and requested moments.
    rows = (pair + ((3, 5, -6, 1),),)
    for length in range(1, 5):
        compare(rows, balanced("+", (x, y, z, w)[:length]), "linear")
    powers = [balanced("*", (x,) * i) for i in (1, 2, 3, 4, 7)]
    mix = [balanced("*", fields) for fields in (
        (x, y), (x, y, z), (x, y, w), (x, x, y, y), (x, x, y, z, z, w),
    )]
    compare(rows, balanced("+", powers + mix), "shared")
    for fields in ((x, x, y), (w, w, x, y), (x, y, z, w), (x,) * 30 + (w,) * 34):
        compare(rows, balanced("*", fields), "one mixed power")
    compare(rows, ("*", ("+", x, y), ("-", z, w)), "quadratic")
    compare(rows, ("*", ("*", y, w), balanced("+", mix)), "outer fields")

    # Different orders of elimination must preserve all correlations.
    u, v = ("col", 1, 1), ("col", 2, 3)
    expr = ("*", ("+", x, u), ("*", ("-", v, u), ("+", v, y)))
    compare((pair, pair, pair), expr, "overlap")
    compare((pair, pair[:1], pair), expr, "singleton")
    compare((pair, pair, pair), ("*", ("+", x, u), ("-", x, u)), "cancel")
    # Seven private sources collapse to single powers of the shared x.
    spokes = [("+", x, ("col", i, 0)) for i in range(1, 8)]
    star = balanced("*", spokes + [("+", x, y)])
    compare((pair,) * 8, star, "shared center")
    assert solve((pair,) * 8, star) == 10 * 4**7
    compare((pair,) + (rows[0],) * 7, star, "nonzero leaf sums")
    deep = x
    for _ in range(31):
        deep = ("-", 3, deep)
    compare(rows, deep, "depth")

    # Sixty-four equal leaves must fit the highest packed field.
    edge = 1000000
    last = ((0, 0, 0, -edge), (0, 0, 0, edge))
    power = balanced("*", (("col", 7, 3),) * 64)
    assert size(power) == (127, 7, 1)
    assert solve((pair,) * 7 + (last,), power) == 256 * edge**64

    # 8192**8 physical choices. Each local product equals six.
    large = (pair * 4096,) * 8
    factors = tuple(
        ("+", 1, ("*", ("col", i, 0), ("col", i, 1)))
        for i in range(8)
    )
    expr = balanced("*", factors)
    assert size(expr)[2] == 256
    assert solve(large, expr) == (7 * 8192) ** 8
    assert solve(large, ("+", expr, 0)) == (7 * 8192) ** 8
    assert solve(large, ("*", x, y)) == 6 * prod(map(len, large))
    assert solve(large, ("*", x, z)) == -5 * 8192**8


if __name__ == "__main__":
    random_checks()
    hand_checks()
    print("512 seeds in two schema orders and all hand checks passed.")
