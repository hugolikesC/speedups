"""Tiny full joins plus independent closed forms for high multiplicity."""

import operator
import sys
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


TEST = {"==": operator.eq, "<": operator.lt, "<=": operator.le,
        ">": operator.gt, ">=": operator.ge, "!=": operator.ne,
        "*": lambda a, b: True}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def col(i, k):
    return ("col", i, k)


def evaluate(tree, chosen):
    if type(tree) is int:
        return tree
    op, a, b = tree
    if op == "col":
        return chosen[a][b]
    return ARITH[op](evaluate(a, chosen), evaluate(b, chosen))


def enumerate_rows(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 4096
    groups = {}
    for choice in product(*tables):
        if all(TEST[op](choice[p][a], choice[c][b])
               for c, (p, a, op, b) in enumerate(edges, 1)):
            label = choice[0][group]
            count, total = groups.get(label, (0, 0))
            groups[label] = count + 1, total + evaluate(expr, choice)
    return tuple((key, *groups[key]) for key in sorted(groups))


def shape(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    n, d, t = shape(expr[1])
    m, e, u = shape(expr[2])
    return n + m + 1, max(d, e) + 1, t * u if expr[0] == "*" else t + u


def verify(tables, edges, group, expr, expected=None):
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if expected is None:
        expected = enumerate_rows(tables, edges, group, expr)
    actual = solve(tables, edges, group, expr)
    assert type(actual) is tuple
    for i, triple in enumerate(actual):
        assert type(triple) is tuple and len(triple) == 3
        assert all(type(x) is int for x in triple) and triple[1] > 0
        assert i == 0 or actual[i - 1][0] < triple[0]
    assert actual == expected, (edges, group, expr, actual, expected)


def boundaries():
    parent = ((9, 0, 5, -10),)
    child = ((2, 3, 0, 0), (7, 5, 0, 0), (-1, 5, 0, 0), (11, 9, 0, 0))
    by_hand = {"==": (2, 6), "<": (1, 11), "<=": (3, 17), ">": (1, 2),
               ">=": (3, 8), "!=": (2, 13), "*": (4, 19)}
    for op, (n, total) in by_hand.items():
        verify((parent, child), ((0, 2, op, 1),), 3, col(1, 0), ((-10, n, total),))
        verify((parent * 2, child), ((0, 2, op, 1),), 3, col(1, 0),
               ((-10, 2 * n, 2 * total),))

    # Distinct keys, a single repeated key, and missing parent keys for !=.
    roots = tuple((k, 1, k, -k) for k in (10, 2, 5, 8, 3, 5))
    for right in (child[:2] + child[3:], child[:1] * 3):
        verify((roots, right), ((0, 0, "!=", 1),), 0, col(1, 0))

    # A later sibling can remove rows after earlier selectors were built.
    formula = ("*", ("+", col(0, 2), col(1, 0)), ("-", col(2, 3), col(1, 2)))
    for p, left, right in product((0, 1), TEST, TEST):
        verify((roots, child, roots), ((0, 0, left, 1), (p, 1, right, 2)), 3, formula)
    # The third branch sees only key 8 after the two earlier filters.
    edges = ((0, 0, "<", 1), (0, 0, "==", 0), (0, 0, ">", 0), (3, 0, "!=", 1))
    verify((roots, child, ((8, 7, 4, -6),), roots, child), edges, 3,
           ("*", ("+", formula, col(3, 2)), ("-", col(4, 0), col(0, 1))))
    # Zero child total leaves all matching groups and their counts intact.
    verify((roots, ((1, -3, 0, 0), (1, 3, 0, 0))), ((0, 1, "==", 0),),
           0, ("*", col(1, 1), col(0, 0)))
    verify(((),), (), 0, 0)
    verify((roots, ()), ((0, 0, "*", 0),), 2, -7)
    verify((roots, child), ((0, 0, "==", 3),), 0, col(0, 1))
    verify((roots,), (), 1, ("-", col(0, 2), col(0, 2)))


def random_case(seed):
    rng = Random(seed)
    count = rng.randrange(1, 7)
    source = []
    edges = []
    for i in range(count):
        rows = [[rng.randrange(-3, 4) for _ in range(4)]
                for _ in range(rng.randrange(1, 4))]
        if i:
            p, a, b = rng.randrange(i), rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(TEST))
            edges.append((p, a, op, b))
            if seed % 2 == 0 and op != "*":
                # Plant one compatible path through every branch.
                delta = {"<": 1, ">": -1, "!=": 1}.get(op, 0)
                rows[0][b] = source[p][0][a] + delta
        if len(rows) > 1 and rng.randrange(4) == 0:
            rows[-1] = rows[0]
        source.append(tuple(map(tuple, rows)))
    if seed % 23 == 0:
        source[rng.randrange(count)] = ()

    x = col(rng.randrange(count), rng.randrange(4))

    def tree(depth):
        if depth == 0 or rng.randrange(5) == 0:
            return rng.choice((x, col(rng.randrange(count), rng.randrange(4)),
                               rng.choice((-1000000, -2, 0, 1, 1000000))))
        a = tree(depth - 1)
        b = a if rng.randrange(6) == 0 else tree(depth - 1)
        candidate = (rng.choice(tuple(ARITH)), a, b)
        return a if shape(candidate)[2] > 64 else candidate

    expr = tree(5)
    if seed % 17 == 0:
        expr = ("-", ("*", x, x), ("*", x, x))
    elif seed % 13 == 0:
        expr = ("*", x, ("+", x, -3))
    return tuple(source), tuple(edges), rng.randrange(4), expr


def extremes():
    tiny = tuple(((1, i, -2, 3), (2, 3, 4, -5)) for i in range(8))
    # Six binomials give 64 terms with overlapping subtree signatures.
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", col(i, 1), col(i + 2, 3)))
    edges = tuple(((i - 1) // 2, 0, "<=", 0) for i in range(1, 8))
    verify(tiny, edges, 0, expr)
    verify(tiny, tuple((p, a, "*" if i % 2 else op, b)
                       for i, (p, a, op, b) in enumerate(edges)), 1, expr)

    rows = ((7, 1, 2, -1000000), (7, -1, 2, -1000000)) * 256
    many = (rows,) * 8
    n = len(rows) ** 8
    assert n > 2**64
    mixed = ("*", ("+", ("*", col(2, 1), col(2, 1)), 3),
             ("-", col(0, 2), col(7, 3)))
    for ops in (("==",) * 7, ("*",) * 7, ("<=", "*", ">=", "==", "*", "<=", "==")):
        edges = tuple((i, 0, op, 0) for i, op in enumerate(ops))
        verify(many, edges, 0, mixed, ((7, n, n * 4 * 1000002),))
        verify(many, edges, 0, col(5, 1), ((7, n, 0),))

    power = col(7, 3)
    power = ("*", power, ("*", power, power))
    for _ in range(4):
        power = ("*", power, power)
    assert shape(power) == (95, 7, 1)
    verify(many, edges, 0, power, ((7, n, n * 1000000**48),))

    binary = ((0, -2, 1, 1), (1, 4, 1, 1)) * 256
    # A root with key zero admits both child keys, so each child mean is one.
    loose, strict = 256 * 512**7, 256**8
    verify((binary,) * 8, ((0, 0, "<=", 0),) * 7, 0,
           ("+", col(0, 1), ("*", col(1, 1), col(2, 1))),
           ((0, loose, -loose), (1, strict, 20 * strict)))


if __name__ == "__main__":
    boundaries()
    for seed in range(640):
        verify(*random_case(seed))
    extremes()
    print("Passed 640 seeded exhaustive joins, boundary cases and large closed forms.")
