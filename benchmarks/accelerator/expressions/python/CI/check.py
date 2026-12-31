"""Small exhaustive comparisons and large closed-form identities."""

import sys
from itertools import product
from math import prod
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


COMPARE = {"==": eq, "!=": ne, "<": lt, ">": gt, "<=": le, ">=": ge,
           "*": lambda x, y: True}
ARITHMETIC = {"+": add, "-": sub, "*": mul}


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    return ARITHMETIC[op](evaluate(a, rows), evaluate(b, rows))


def oracle(tables, edges, group, expr):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    groups = {}
    for rows in product(*tables):
        for j, (i, a, op, b) in enumerate(edges, 1):
            if not COMPARE[op](rows[i][a], rows[j][b]):
                break
        else:
            key = rows[0][group]
            count, value = groups.get(key, (0, 0))
            groups[key] = count + 1, value + evaluate(expr, rows)
    return tuple((key, *groups[key]) for key in sorted(groups))


def verify(tables, edges, group, expr, expected=None):
    if expected is None:
        expected = oracle(tables, edges, group, expr)
    result = solve(tables, edges, group, expr)
    assert type(result) is tuple
    for triple in result:
        assert type(triple) is tuple and len(triple) == 3
        assert all(type(v) is int for v in triple) and triple[1] > 0
    assert result == expected, (expr, edges, group, result, expected)
    return result


def orientations():
    # The parent key is 2 and child keys include two copies of 2.
    parent = ((11, 2, -5, 10),)
    child = tuple((0, 0, 0, y) for y in (4, 2, 1, 2))
    answers = {"<": (1, 4), "<=": (3, 8), ">": (1, 1), ">=": (3, 5),
               "==": (2, 4), "!=": (2, 5), "*": (4, 9)}
    for op, pair in answers.items():
        verify((parent, child), ((0, 1, op, 3),), 2, ("col", 1, 3), ((-5, *pair),))

    # Try both choices of indexed side, equal cardinality, ties and extremes.
    domains = ((0,), (1, 1), (-2, 3, 0), (-1_000_000, 2, 1, 2, 0, 1_000_000))
    for xs, ys, op in product(domains, domains, COMPARE):
        p = tuple((x, -x, i - 7, x) for i, x in enumerate(xs))
        c = tuple((4, y, 2 - i, y) for i, y in enumerate(ys))
        delta = ("-", ("col", 0, 0), ("col", 1, 1))
        verify((p, c), ((0, 0, op, 1),), 2, ("*", delta, delta))


def hand_cases():
    x = ("col", 0, 0)
    y = ("col", 1, 3)
    root = ((-2, 7, -1, 0), (2, 7, 1, 0), (3, -8, 4, 0))
    child = ((5, 0, 0, -1), (5, 0, 0, 1))
    verify((root,), (), 1, x, ((-8, 1, 3), (7, 2, 0)))
    verify((root,), (), 1, ("*", x, x), ((-8, 1, 9), (7, 2, 8)))
    verify((root, child), ((0, 2, "==", 3),), 1, ("*", x, y), ((7, 2, 4),))
    verify((root, child), ((0, 0, "*", 0),), 1, y, ((-8, 2, 0), (7, 4, 0)))
    verify((root, child), ((0, 0, "*", 0),), 1, -3, ((-8, 2, -6), (7, 4, -12)))
    verify((root, child), ((0, 2, "==", 0),), 1, 1, ())
    verify((root, child), ((0, 2, "!=", 3),), 1, ("-", ("*", x, y), ("*", y, x)))
    verify(((),), (), 0, 7, ())
    verify((root, ()), ((0, 2, "*", 2),), 1, -10, ())
    blend = ("+", ("+", x, y), ("-", ("col", 2, 0), ("col", 3, 2)))
    cube = ("*", blend, ("*", blend, blend))  # 64 terms before collection
    verify((root, child, root, root), ((0, 2, ">=", 3), (0, 2, "<=", 0),
                                      (1, 3, "!=", 2)), 1, cube)

    # Distinct parent keys all select the same interior prefix. The child
    # has an additional unrestricted table whose signed sum vanishes.
    parents = tuple((k, 4, k, -k) for k in (2, 3, 4, 5))
    choices = ((1, 8, 8, -8), (1, 5, 5, 5), (6, 2, 2, 1))
    extra = ((0, 0, -7, 1), (0, 0, 7, 1))
    edges = ((0, 0, ">", 0), (1, 1, "*", 2))
    verify((parents, choices, extra), edges, 1, ("col", 2, 2), ((4, 16, 0),))
    verify((parents, choices, extra), edges, 0, ("*", x, y))
    # Every adjacent edge has a match, but no middle row satisfies both.
    verify((((1, 0, 0, 0),), ((0, 5, 0, 0), (1, 4, 0, 0)), ((5, 0, 0, 0),)),
           ((0, 0, "==", 0), (1, 1, ">=", 0)), 0, 1, ())


def large():
    rows = tuple(((7, 0, 1, (-1)**i * 1_000_000),) * 512 for i in range(8))
    edges = ((0, 0, "==", 0), (0, 1, "<", 2), (2, 2, "<=", 2),
             (1, 2, ">", 1), (4, 1, ">=", 1), (2, 0, "!=", 1), (6, 3, "*", 3))
    count = 512**8
    delta = ("-", ("col", 0, 3), ("col", 7, 3))
    verify(rows, edges, 0, ("*", delta, delta), ((7, count, count * 2_000_000**2),))
    power = ("col", 7, 3)
    for _ in range(4):
        power = ("*", power, power)
    power = ("*", power, ("*", power, power))  # 95 nodes, 48 leaves
    verify(rows, edges, 0, power, ((7, count, count * 1_000_000**48),))

    # Every root threshold has a different number of matches per branch.
    n, copies = 64, 32
    a = tuple((5, x, 0, 0) for x in range(n))
    b = tuple((0, 0, y, 1) for y in reversed(range(n))) * copies
    edges = ((0, 1, "<=", 2),) * 7
    count = total = 0
    for x in range(n):
        ways = copies * (n - x)
        count += ways**7
        total += x * copies * sum(range(x, n)) * ways**6
    assert count > 2**64
    verify((a,) + (b,) * 7, edges, 0, ("*", ("col", 0, 1), ("col", 1, 2)),
           ((5, count, total),))


def expression(rng, n, depth):
    if depth == 0 or rng.randrange(5) == 0:
        if rng.randrange(4) == 0:
            return rng.choice((-1_000_000, -3, -1, 0, 2, 1_000_000)), 1
        return ("col", rng.randrange(n), rng.randrange(4)), 1
    left, x = expression(rng, n, depth - 1)
    if rng.randrange(5) == 0:
        right, y = left, x
    else:
        right, y = expression(rng, n, depth - 1)
    op = rng.choice(("+", "-", "*", "*"))
    size = x * y if op == "*" else x + y
    if size > 64:
        return left, x
    return (op, left, right), size


def seeded():
    seen = set()
    nonempty = 0
    offset = {"<": 1, "<=": 0, ">": -1, ">=": 0, "==": 0, "!=": -1}
    for seed in range(640):
        rng = Random(seed)
        n = rng.randint(1, 8)
        edges = []
        tables = []
        for i in range(n):
            size = rng.randint(1, 3 if n <= 6 else 2)
            table = [[rng.randint(-3, 3) for _ in range(4)] for _ in range(size)]
            if i:
                parent = 0 if seed % 7 == 0 else rng.randrange(i)
                a, b = rng.randrange(4), rng.randrange(4)
                op = rng.choice(tuple(COMPARE))
                edges.append((parent, a, op, b))
                seen.add(op)
                if seed % 3 and op != "*":
                    table[0][b] = tables[parent][0][a] + offset[op]
            if size > 1 and rng.randrange(4) == 0:
                table[-1] = table[0].copy()
            tables.append(table)
        if seed % 19 == 0:
            tables[rng.randrange(n)] = []
        for table in tables:
            rng.shuffle(table)
        tables = tuple(tuple(map(tuple, table)) for table in tables)
        expr, _ = expression(rng, n, 5)
        result = verify(tables, tuple(edges), rng.randrange(4), expr)
        nonempty += bool(result)
    assert seen == set(COMPARE) and nonempty > 360


if __name__ == "__main__":
    orientations()
    hand_cases()
    large()
    seeded()
    print("All orientations, hand cases, large checks and 640 random trials passed")
