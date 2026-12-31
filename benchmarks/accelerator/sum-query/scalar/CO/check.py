"""Independent exhaustive and analytic checks for the scalar join solver."""

from itertools import permutations, product
from math import prod
import operator
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
             "<=": operator.le, ">": operator.gt, ">=": operator.ge,
             "*": lambda x, y: True}
REVERSE = {"==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<=", "*": "*"}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def col(i, k):
    return "col", i, k


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    return ARITH[op](evaluate(left, rows), evaluate(right, rows))


def exhaustive(tables, edges, expr):
    assert prod(max(1, len(t)) for t in tables) <= 2048
    answer = 0
    for rows in product(*tables):
        for child, (parent, a, op, b) in enumerate(edges, 1):
            if not RELATIONS[op](rows[parent][a], rows[child][b]):
                break
        else:
            answer += evaluate(expr, rows)
    return answer


def shape(expr, width):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 1
    op, a, b = expr
    if op == "col":
        assert 0 <= a < width and 0 <= b < 4
        return 1, 1, 1
    assert op in ARITH
    n1, d1, t1 = shape(a, width)
    n2, d2, t2 = shape(b, width)
    return 1 + n1 + n2, 1 + max(d1, d2), t1 * t2 if op == "*" else t1 + t2


def check(tables, edges, expr, expected=None):
    assert len(edges) + 1 == len(tables) <= 8
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if expected is None:
        expected = exhaustive(tables, edges, expr)
    value = solve(tables, edges, expr)
    assert type(value) is int and value == expected, (
        tuple(map(len, tables)), edges, expr, value, expected)
    return value


def random_tree(seed):
    rng = Random(seed)
    width = 1 + seed % 8
    tables = []
    edges = []
    choices = (-1000000, -3, -2, -1, 0, 0, 1, 2, 1000000)
    capacity = 2048
    for i in range(width):
        size = rng.randint(1, min(4, capacity))
        capacity //= size
        if seed % 17 == 0 and i == seed % width:
            size = 0
        rows = []
        for _ in range(size):
            if rows and rng.randrange(5) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(rng.choice(choices) for _ in range(4)))
        rng.shuffle(rows)
        tables.append(tuple(rows))
        if i:
            parent = (0, i - 1, rng.randrange(i))[seed % 3]
            op = rng.choice(tuple(RELATIONS)) if seed % 11 else "*"
            edges.append((parent, rng.randrange(4), op, rng.randrange(4)))

    def leaf():
        return col(rng.randrange(width), rng.randrange(4))

    pool = (leaf(), leaf(), leaf(), rng.choice(choices), rng.randint(-5, 5))
    parts = [rng.choice(pool) for _ in range(rng.randint(2, 7))]
    while len(parts) > 1:
        i = rng.randrange(len(parts) - 1)
        parts[i:i + 2] = [(rng.choice(("+", "*", "-", "*")), parts[i], parts[i + 1])]
    expr = parts[0]
    x = pool[0]
    mode = seed % 13
    if mode == 0:
        expr = rng.choice(choices)
    elif mode == 1:
        expr = x
    elif mode == 2:
        expr = ("-", expr, expr)
    elif mode == 3:
        expr = ("*", ("*", x, x), ("*", x, x))
    elif mode == 4:
        expr = ("+", ("-", expr, expr), x)
    elif mode == 5:
        expr = ("*", ("+", x, pool[1]), ("-", pool[2], x))
    return tuple(tables), tuple(edges), expr


def swap(expr):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return col(1 - a, b)
    return op, swap(a), swap(b)


def check_orientations():
    # Include few parent thresholds, repeated and distinct child keys, missing
    # keys, uniform cuts, singleton inputs and disjoint ranges.
    pairs = (
        ((0,), (1,)),
        ((-1, -1, -1), (-2, -1, 0, 2)),
        ((0, 1, 2), (1,)),
        ((-3, -2, -1), (1, 2, 3, 4)),
        ((0, 0, 1, 1), (-3, -2, -1, 0, 1, 2, 3, 4, 5)),
        ((-2, 2, -1, 0, 1), (-2, -1, 0, 0, 2, 4)),
        ((-1, 2, 0, 0, 2), (0, 2) * 6),
        ((3, 4, 3, 4), (1, 2, 6, 7)),
        ((-2, 0, -1, 2), (-1, 0, -2, 2)),
        ((0, 0, 0, 5, 5), (3, 3, 3, 3, 4, 4, 4, 4)),
    )
    x, y = col(0, 0), col(1, 3)
    exprs = (1, ("*", x, y), ("*", ("+", x, y), ("-", y, 2)))
    count = 0
    for left, right in pairs:
        parent = tuple((i - 1, 2, k, -2) for i, k in enumerate(left))
        child = tuple((2, k, 1, 3 - i) for i, k in enumerate(right))
        for op in RELATIONS:
            edge = ((0, 2, op, 1),)
            reverse = ((0, 1, REVERSE[op], 2),)
            for expr in exprs:
                forward = check((parent, child), edge, expr)
                backward = check((child, parent), reverse, swap(expr))
                assert forward == backward
                count += 2
    return count


def balanced(factors):
    if len(factors) == 1:
        return factors[0]
    middle = len(factors) // 2
    return "*", balanced(factors[:middle]), balanced(factors[middle:])


def check_limits():
    pair = ((-1, 2, 3, 5), (1, -2, 4, -7))
    tables = (pair,) * 8
    edges = ((0, 0, "<=", 0), (0, 0, ">=", 0), (1, 0, "!=", 0),
             (1, 0, "*", 0), (2, 0, "==", 0), (4, 0, "<=", 0), (0, 0, "*", 0))
    expr = balanced([("-", col(i, 2), col(i + 1, 3)) for i in range(6)])
    assert shape(expr, 8)[2] == 64
    check(tables, edges, expr)
    check(tables, edges, balanced([col(7, 3)] * 48))
    check(tables, edges, balanced([col(0, i % 4) for i in range(48)]))
    deep = col(0, 0)
    for k in range(31):
        deep = ("-", deep, col(k % 8, k % 4))
    check(tables, edges, deep)

    # A zero signed sum for one column need not kill another term.
    cross = ((0, 0, "*", 0),)
    check((pair, pair), cross, ("+", col(1, 1), col(0, 2)), 14)
    check((pair, pair), cross, ("*", col(0, 2), col(1, 1)), 0)
    check((pair, pair), ((0, 0, "==", 0),), ("*", col(0, 1), col(1, 1)), 8)
    check((pair, pair), ((0, 0, "!=", 0),), ("*", col(0, 1), col(1, 1)), -8)


def check_components():
    # Change the order in which three disconnected pairs are contracted.
    # Both unrestricted children have parents in earlier nontrivial trees.
    edges = ((0, 0, "<=", 0), (1, 2, "*", 3), (2, 0, "!=", 0),
             (3, 1, "*", 2), (4, 0, ">=", 0))
    a = ("+", col(0, 1), col(1, 2))
    b = ("-", col(2, 3), col(3, 2))
    c = ("+", col(4, 1), col(5, 3))
    exprs = (
        ("*", ("*", a, b), c),
        ("-", ("*", a, b), ("*", b, a)),
        ("+", ("*", col(0, 0), col(5, 1)), ("-", b, 5)),
    )
    rows = ((-1, 2, -3, 9), (1, -1, 4, -7), (0, 0, -2, 5), (-1, 2, -3, 9))
    for sizes in permutations((2, 3, 4)):
        tables = tuple(table for size in sizes for table in (rows[:size], rows[:2]))
        for expr in exprs:
            check(tables, edges, expr)


def check_large():
    # Eight independent choices. The squared difference averages 18 and
    # the same-row product averages (35 - 8) / 2. Five tables are unused.
    m = 16384
    rows = ((0, -3, 7, 5), (1, 3, 2, -4)) * (m // 2)
    diff = ("-", col(0, 1), col(1, 1))
    expr = ("+", ("*", diff, diff), ("*", col(2, 2), col(2, 3)))
    independent = tuple((i - 1, 3, "*", 2) for i in range(1, 8))
    check((rows,) * 8, independent, expr, 63 * m ** 8 // 2)
    check((rows,) * 8, independent, -3, -3 * m ** 8)

    # At root key k the six restrictions allow respectively n-k-1, n-k,
    # one, n-1, k, and k+1 rows. The last table is unconstrained.
    n = 2048
    items = tuple((k, 1, 0, -k) for k in range(n))
    edges = tuple((0, 0, op, 0) for op in ("<", "<=", "==", "!=", ">", ">=", "*"))
    count = sum((n - k - 1) * (n - k) * (n - 1) * k * (k + 1) * n for k in range(n))
    assert count > 2 ** 64
    check((items,) * 8, edges, 1, count)
    # Keys of the unrestricted table and root have the same mean by symmetry.
    check((items,) * 8, edges, ("+", col(0, 0), col(7, 0)), count * (n - 1))


def main():
    for seed in range(640):
        check(*random_tree(seed))
    orientations = check_orientations()
    check_limits()
    check_components()
    check_large()
    print("Passed 640 random trees,", orientations, "orientation checks,"
          " 8 limit cases, 18 component cases and 4 large cases.")


if __name__ == "__main__":
    main()
