"""Exhaustive independent checks for integer sums over comparison trees."""

from itertools import product
from math import prod
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = {"<": lt, ">": gt, "<=": le, ">=": ge, "==": eq, "!=": ne, "*": lambda x, y: True}
REVERSED = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "==": "==", "!=": "!=", "*": "*"}


def shape(expr, size):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    op, left, right = expr
    if op == "col":
        assert 0 <= left < size and 0 <= right < 4
        return 1, 1, 1
    a, d, x = shape(left, size)
    b, e, y = shape(right, size)
    return 1 + a + b, 1 + max(d, e), x * y if op == "*" else x + y


def evaluate(expr, selected):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return selected[left][right]
    a, b = evaluate(left, selected), evaluate(right, selected)
    if op == "+":
        return a + b
    if op == "*":
        return a * b
    assert op == "-"
    return a - b


def verify(tables, edges, expr, expected=None):
    assert len(edges) + 1 == len(tables) <= 8
    nodes, height, terms = shape(expr, len(tables))
    assert nodes <= 95 and height <= 32 and terms <= 64
    if expected is None:
        assert prod(max(len(t), 1) for t in tables) <= 4096
        expected = 0
        for selected in product(*tables):
            for i, (parent, a, op, b) in enumerate(edges, 1):
                if not RELATIONS[op](selected[parent][a], selected[i][b]):
                    break
            else:
                expected += evaluate(expr, selected)
    result = solve(tables, edges, expr)
    assert type(result) is int and result == expected, (tables, edges, expr, expected, result)
    return result


def orientation():
    a = ((11, -3, -5, 0), (11, -3, 2, 0), (15, 8, 1, 0),
         (16, 2, 0, 0), (19, 4, 3, 0), (11, -3, 2, 0))
    b = ((-2, 0, 0, 2), (9, 0, 0, 5), (4, 0, 0, -3),
         (3, 0, 0, 8), (-6, 0, 0, 2), (9, 0, 0, 1))
    x, y = ("col", 0, 2), ("col", 1, 0)
    for op, reverse in REVERSED.items():
        for left, right in ((a, b), (a[:1], b), (a, b[:1]), (a[:1] * 70 + a, b),
                            (a[:2], b), (a, b[-1:] * 3)):
            ab = ((0, 1, op, 3),)
            ba = ((0, 3, reverse, 1),)
            for f, g in ((1, 1), (x, ("col", 1, 2)), (y, ("col", 0, 0)),
                         (("-", ("*", x, y), y), ("-", ("*", ("col", 1, 2),
                          ("col", 0, 0)), ("col", 0, 0)))):
                assert verify((left, right), ab, f) == verify((right, left), ba, g)


def generate(seed):
    random = Random(seed)
    size = random.choice((1, 2, 3, 3, 4, 4, 5, 5, 6, 7, 8))
    pool = (-1_000_000, -9, -3, -1, 0, 0, 1, 2, 3, 9, 1_000_000)
    tables, edges = [], []
    limit = 512
    anchor = seed % 4 != 0
    for i in range(size):
        length = random.randint(1, min(4, limit))
        limit //= length
        table = []
        for j in range(length):
            if anchor and j == 0:
                row = tuple(random.randint(-3, 3) for _ in range(4))
            elif j and random.randrange(4) == 0:
                row = random.choice(table)
            else:
                row = tuple(random.choice(pool) for _ in range(4))
            table.append(row)
        if i:
            p, a, b = random.randrange(i), random.randrange(4), random.randrange(4)
            op = random.choice(tuple(RELATIONS))
            edges.append((p, a, op, b))
            if anchor and op != "*":
                key = tables[p][0][a] + {"<": 1, ">": -1, "!=": -1}.get(op, 0)
                table[0] = table[0][:b] + (key,) + table[0][b + 1:]
        tables.append(tuple(table))
    if seed % 37 == 0:
        tables[random.randrange(size)] = ()

    def field():
        return "col", random.randrange(size), random.randrange(4)

    def make(n):
        if n == 1:
            return random.choice(pool) if random.randrange(5) == 0 else field()
        cut = random.randrange(1, n)
        return random.choice(("+", "-", "*", "*")), make(cut), make(n - cut)

    a, b = field(), field()
    kind = seed % 11
    if kind == 0:
        expr = random.choice(pool)
    elif kind == 1:
        expr = a
    elif kind == 2:
        expr = ("*", ("*", a, a), ("+", b, -3))
    elif kind == 3:
        f = make(5)
        expr = ("-", f, f)
    elif kind == 4:
        expr = ("-", ("*", a, b), ("*", b, a))
    elif kind == 5:
        expr = ("+", ("*", ("-", a, ("col", a[1], 3)), b), a)
    else:
        expr = make(random.randint(2, 11))
    return tuple(tables), tuple(edges), expr


def limits():
    m = 1_000_000
    t = ((0, 1, 2, m), (1, -1, 3, -m))
    x, y = ("col", 0, 3), ("col", 1, 3)
    verify(((),), (), 12)
    verify((t,), (), x)
    verify((t,), (), ("-", x, x))
    verify((t, t), ((0, 0, "==", 0),), ("-", ("col", 1, 0), ("col", 0, 0)))
    deep = x
    for _ in range(31):
        deep = ("-", 7, deep)
    verify((t,), (), deep)
    high = ("*", x, y)
    for _ in range(3):
        high = ("*", high, high)
    formula = ("*", high, ("*", high, high))
    assert shape(formula, 2)[0] == 95
    verify((t, t), ((0, 1, "!=", 1),), formula)
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", ("col", i, 3), ("col", i + 1, 1)))
    assert shape(expr, 8)[2] == 64
    edges = ((0, 0, "==", 0), (0, 1, ">=", 1), (1, 3, "*", 2),
             (2, 3, "!=", 3), (3, 1, "<", 1), (5, 0, "<=", 0), (1, 2, ">", 0))
    verify((t,) * 8, edges, expr)
    verify((t,) * 8, ((0, 0, "*", 1),) * 7, expr)
    # Zero subtotal for one projection does not suppress its sibling term.
    pairs = ((0, 0, 1, 8), (1, 0, 1, -8))
    verify((t, pairs, t), ((0, 1, "*", 1), (1, 0, "==", 0)),
           ("+", y, ("*", y, ("col", 2, 3))))


def cancellations():
    # A zero grand total does not imply zero complement sums. Excluding
    # one signed key at a time exposes all the missing contributions.
    root = ((0, 3, 1, 0), (1, 8, 1, -7), (2, 5, -1, 9))
    signed = ((0, 4, 2, 0), (1, -4, 1, 9))
    x, y, z = ("col", 0, 1), ("col", 1, 1), ("col", 2, 1)
    assert verify((root, signed), ((0, 0, "!=", 0),), ("*", x, y)) == 20

    # These two terms share a child projection that cancels at every key.
    # Their sibling term needs the live counts, even at those same keys.
    zeroes = ((0, 7, 1, 1), (1, 8, 0, 0), (0, -7, 1, 1), (1, -8, 0, 0))
    expr = ("+", ("+", ("*", z, x), ("*", z, y)), y)
    edges = ((0, 0, "==", 0), (0, 0, "==", 0))
    extra = ((0, 8, 0, 0), (1, -2, 0, 0), (1, 3, 0, 0))
    assert verify((root, extra, zeroes), edges, expr) == 18
    # A fixed child removes one of the parent's keys after the upper
    # equality link has already been inspected. Other equalities stay live.
    chain = ((0, 0, "==", 0), (1, 0, "==", 0), (2, 0, "<", 0))
    tables = (root, extra, zeroes, ((1, 2, 3, 4),))
    verify(tables, chain, ("+", ("col", 2, 0), ("*", x, y)))

    # Two local sums multiply without treating fields in a row independently.
    at = ("-", x, ("col", 0, 2))
    bt = ("+", y, ("col", 1, 2))
    for op in RELATIONS:
        verify((root, extra), ((0, 0, op, 0),), ("*", at, bt))
        verify((root, extra), ((0, 0, op, 0),), ("-", ("*", at, bt), ("*", bt, at)))


def large():
    # The two strict links exclude keys 0 and 2 at the root. For key 1,
    # multiplicities in units of m are 1, 1, 2, 2, 2, 1, 1 and 3.
    m = 256
    table = ((0, 0, 0, 0), (1, 0, 0, 0), (2, 0, 0, 0)) * m
    tables = (table,) * 8
    edges = tuple((0, 0, op, 0) for op in ("==", "!=", ">=", "<=", ">", "<", "*"))
    counts = 24 * m**8
    assert counts > 2**64
    verify(tables, edges, 1, counts)
    a, b, c, d, e, f, g, h = (("col", i, 0) for i in range(8))
    # The first product is always -4. The next averages zero, and the
    # last sum averages two over the two inclusive choices on each side.
    expr = ("+", ("*", ("+", a, b), ("-", f, g)),
            ("+", ("*", ("-", c, 1), ("+", h, 1)), ("+", d, e)))
    verify(tables, edges, expr, -2 * counts)
    cross = ((0, 2, "*", 2),) * 7
    verify(tables, cross, ("*", a, h), (3 * m)**8)
    verify(tables, cross, ("*", ("-", a, 1), ("*", b, h)), 0)


if __name__ == "__main__":
    orientation()
    limits()
    cancellations()
    for seed in range(1600):
        verify(*generate(seed))
    large()
    print("Orientation, limits, 1600 random cases and analytic large checks passed.")
