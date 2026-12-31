"""Direct enumeration on small tables and independent large identities."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


OPS = ("*", "==", "!=", "<", "<=", ">", ">=")
REVERSE = {"*": "*", "==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<="}


def col(i, field):
    return ("col", i, field)


def applies(parent, relation, child):
    if relation == "==":
        return child == parent
    if relation == "!=":
        return child != parent
    if relation == "<":
        return child > parent
    if relation == "<=":
        return child >= parent
    if relation == ">":
        return child < parent
    if relation == ">=":
        return child <= parent
    assert relation == "*"
    return True


def value(expr, selection):
    if isinstance(expr, int):
        return expr
    op, left, right = expr
    if op == "col":
        return selection[left][right]
    a = value(left, selection)
    b = value(right, selection)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def check(tables, edges, expr, known=None):
    expected = 0
    for selection in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not applies(selection[p][a], op, selection[i][b]):
                break
        else:
            expected += value(expr, selection)
    if known is not None:
        assert expected == known
    answer = solve(tables, edges, expr)
    assert type(answer) is int and answer == expected, (tables, edges, expr, expected, answer)
    return expected


def swap(expr):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return col(1 - x, y)
    return (op, swap(x), swap(y))


def boundaries():
    # Few parent thresholds, many distinct signed child keys, ties at both ends.
    left = ((-2, 3, -6, 2), (0, 0, -1, 6), (2, 4, 0, 2), (-2, -5, 2, -7))
    right = tuple((i, 2 - i, i // 2, i * i - 3) for i in range(-6, 7)) + ((2, -5, 0, 1),)
    x, y, z = col(0, 1), col(1, 0), col(1, 3)
    for op in OPS:
        for expr in (7, x, z, ("*", y, y), ("+", ("*", x, z), y),
                     ("-", ("*", x, y), ("*", col(0, 2), y)),
                     ("*", ("-", x, z), ("+", x, y))):
            result = check((left, right), ((0, 0, op, 2),), expr)
            check((right, left), ((0, 2, REVERSE[op], 0),), swap(expr), result)
        check(((), right), ((0, 0, op, 2),), 1, 0)
        check((left, ()), ((0, 0, op, 2),), y, 0)

    # Total weight zero, but removing one bucket leaves the opposite weight.
    a = ((0, 1, 0, 0), (5, 1, 0, 0))
    b = ((0, -4, 0, 0), (1, 4, 0, 0))
    check((a, b), ((0, 0, "!=", 0),), col(1, 1), 4)
    check((a, b), ((0, 0, "!=", 0),), ("+", col(1, 1), x), 7)
    check((a, b), ((0, 0, ">", 0),), 1, 2)
    check((a, b), ((0, 0, "*", 0),), ("*", col(1, 1), col(1, 1)), 64)

    # Repeated keys and transitive equalities. Physical duplicate rows survive.
    first = ((2, 1, 2, 3), (2, 1, 2, 3), (-5, -2, 0, 7))
    middle = ((4, 2, 1, -2), (9, 2, 1, 2), (1, -5, 0, 0))
    last = ((8, 1, 2, 1), (0, 2, -5, 7))
    edges = ((0, 0, "==", 1), (1, 1, "==", 2))
    diff = ("-", col(0, 0), col(2, 2))
    check((first, middle, last), edges, diff, 0)
    check((first, middle, last), edges, ("+", diff, 3), 15)
    check((first, middle, last), edges, ("*", col(1, 3), col(1, 3)), 16)

    # Some summary coordinates vanish after folding an independent branch.
    child = ((1, 1, 2, 3), (5, 2, 0, -1))
    edges = ((0, 1, "<", 2), (1, 1, "*", 0), (0, 0, "!=", 2))
    expr = ("+", ("*", col(0, 0), col(2, 1)), ("*", col(1, 3), col(3, 1)))
    check((first, middle, b, child), edges, expr)


def compression():
    # Ignore changing fields only if no edge or arithmetic node observes them.
    anchors = ((1, -2, 1, 3), (-1, 0, 5, 4), (1, 1, 0, 7))
    for k in range(1, 5):
        rows = tuple(tuple(i % (j + 2) - j if j < k else i for j in range(4))
                     for i in range(300))
        term = ("*", col(1, 0), ("*", col(1, 0), col(1, 0)))
        for j in range(1, k):
            term = ("+", term, ("*", col(1, j), j))
        for op in ("==", "<=", "*"):
            expr = ("+", ("*", term, col(0, 1)), col(0, 2))
            check((anchors, rows), ((0, 0, op, 0),), expr)
            check((rows, anchors), ((0, 0, op, 0),), swap(expr))
    repeated = anchors * 96
    four = ("*", ("+", col(0, 0), col(0, 1)), ("-", col(0, 2), col(0, 3)))
    check((repeated,), (), four)
    check((repeated, anchors), ((0, 2, "!=", 1),), ("*", four, col(1, 3)))
    # All parent keys are absent from this signed child summary.
    disjoint = tuple((i, i - 12, i % 4, -1) for i in range(7, 26))
    for expr in (col(1, 1), ("+", col(0, 3), col(1, 1))):
        check((anchors, disjoint), ((0, 0, "!=", 0),), expr)
    decoy = (anchors[0],) * 64 + tuple((i, i, i, i) for i in range(220))
    check((decoy, anchors), ((0, 0, ">", 1),), ("*", col(0, 2), col(1, 3)))


def limits():
    # Every rotation satisfies all relations on every row, including strict
    # comparisons. Six binary sums give 64 terms crossing sibling branches.
    delta = {"==": 0, "!=": 1, "<": 2, "<=": 0, ">": -1, ">=": 0, "*": 4}
    expr = 1
    for i in range(6):
        pair = ("+" if i % 2 else "-", col(i, 1), col((i + 3) % 8, 2))
        expr = ("*", expr, pair)
    for start in range(7):
        keys = [-2]
        edges = []
        for j, parent in enumerate((0, 0, 1, 2, 1, 5, 0)):
            op = OPS[(start + j) % len(OPS)]
            keys.append(keys[parent] + delta[op])
            edges.append((parent, 0, op, 0))
        tables = tuple(((k, i + 3, 1 - i, 1000000), (k, 2 - i, -i, -999999))
                       for i, k in enumerate(keys))
        check(tables, tuple(edges), -7, -7 * 256)
        check(tables, tuple(edges), expr)

    # A 95-node product with repeated row references and large signed fields.
    parts = [col(i % 8, 3) for i in range(48)]
    while len(parts) > 1:
        pairs = [("*", parts[j], parts[j + 1]) for j in range(0, len(parts) - 1, 2)]
        if len(parts) % 2:
            pairs.append(parts[-1])
        parts = pairs
    check(tables, tuple(edges), parts[0])
    deep = col(5, 3)
    for i in range(31):
        deep = ("-", deep, i)
    check(tables, tuple(edges), deep)


def randomized():
    rng = Random(478213)
    for trial in range(760):
        n = rng.randint(1, 8)
        budget = 120
        tables = []
        for i in range(n):
            length = rng.randint(1, min(5, budget))
            budget //= length
            rows = tuple(tuple(rng.randint(-3, 3) for _ in range(4)) for _ in range(length))
            if rng.randrange(5) == 0:
                rows = rows[:1] * length
            tables.append(rows)
        if trial % 37 == 0:
            tables[rng.randrange(n)] = ()
        edges = tuple((rng.randrange(i), rng.randrange(4), rng.choice(OPS), rng.randrange(4))
                      for i in range(1, n))

        def tree(depth):
            if not depth or rng.randrange(6) == 0:
                if rng.randrange(5) == 0:
                    return rng.randint(-4, 4)
                return col(rng.randrange(n), rng.randrange(4))
            return (rng.choice(("+", "-", "*")), tree(depth - 1), tree(depth - 1))

        expr = tree(3)
        if trial % 5 == 0:
            expr = ("*", expr, ("-", col(0, 2), col(n - 1, 3)))
        elif trial % 5 == 1:
            expr = ("-", ("+", expr, tree(2)), expr)
        elif trial % 5 == 2:
            x = col(rng.randrange(n), rng.randrange(4))
            expr = ("+", ("*", x, x), ("*", x, expr))
        check(tuple(tables), edges, expr)


def large_identity():
    # 2**112 independent selections. The first field has zero mean, yet its
    # square is always 10**12. Each other table contributes a mean of -2.
    size = 16384
    rows = ((1000000, 1, 0, 0), (-1000000, -5, 0, 0)) * (size // 2)
    tables = (rows,) * 8
    edges = tuple(((i - 1) // 2, 0, "*", 0) for i in range(1, 8))
    expr = ("*", col(0, 0), col(0, 0))
    for i in range(1, 8):
        expr = ("*", expr, col(i, 1))
    assert solve(tables, edges, 1) == size**8
    assert solve(tables, edges, expr) == size**8 * 10**12 * (-2)**7


if __name__ == "__main__":
    boundaries()
    compression()
    limits()
    randomized()
    large_identity()
    print("Passed 760 random trees, focused comparisons and large exact identities.")
