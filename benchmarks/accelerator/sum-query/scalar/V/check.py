"""Independent selection-by-selection checks of the scalar planner."""

import sys
from itertools import product
from math import factorial, prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def accept(x, op, y):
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


def evaluate(node, selected):
    if type(node) is int:
        return node
    op, left, right = node
    if op == "col":
        return selected[left][right]
    x = evaluate(left, selected)
    y = evaluate(right, selected)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def brute(tables, edges, expr):
    answer = 0
    for selected in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not accept(selected[p][a], op, selected[i][b]):
                break
        else:
            answer += evaluate(expr, selected)
    return answer


def shape(node):
    if type(node) is int or node[0] == "col":
        return 1, 1, 1
    n, d, t = shape(node[1])
    m, e, u = shape(node[2])
    return 1 + n + m, 1 + max(d, e), t * u if node[0] == "*" else t + u


def verify(tables, edges, expr, expected=None):
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    if expected is None:
        assert prod(map(len, tables)) <= 4096
        expected = brute(tables, edges, expr)
    answer = solve(tables, edges, expr)
    assert type(answer) is int and answer == expected, (edges, expr, answer, expected)


def field(i, k):
    return "col", i, k


def formula(rng, n, depth, budget):
    if not depth or rng.randrange(5) == 0:
        if rng.randrange(4) == 0:
            return rng.choice((-1_000_000, -3, 0, 1, 2, 1_000_000))
        return field(rng.randrange(n), rng.randrange(4))
    op = rng.choice(("+", "-", "*", "*")) if budget > 1 else "*"
    if op == "*":
        left = rng.randint(1, min(8, budget))
        right = budget // left
    else:
        left = rng.randrange(1, budget)
        right = budget - left
    return op, formula(rng, n, depth - 1, left), formula(rng, n, depth - 1, right)


def randomized():
    rng = Random(731968)
    operators = ("<", "<=", ">", ">=", "==", "!=", "*")
    for trial in range(840):
        n = rng.randrange(1, 9)
        edges = tuple((rng.randrange(i), rng.randrange(4), rng.choice(operators),
                       rng.randrange(4)) for i in range(1, n))
        tables = []
        remaining = 160
        witnesses = []
        for i in range(n):
            # Keep a known path in most trees so even deep joins get exercised.
            first = [rng.randint(-3, 3) for _ in range(4)]
            if i and trial % 4:
                p, a, op, b = edges[i - 1]
                delta = 1 if op in ("<", "!=") else -1 if op == ">" else 0
                first[b] = witnesses[p][a] + delta
            witnesses.append(tuple(first))
            length = rng.randint(1, min(4, remaining))
            remaining //= length
            rows = [tuple(first)]
            while len(rows) < length:
                if rng.randrange(4) == 0:
                    rows.append(rng.choice(rows))
                else:
                    rows.append(tuple(rng.randint(-3, 3) for _ in range(4)))
            rng.shuffle(rows)
            tables.append(tuple(rows))
        if trial % 37 == 0:
            tables[rng.randrange(n)] = ()
        expr = formula(rng, n, 5, 32)
        if trial % 17 == 0:
            term = field(rng.randrange(n), rng.randrange(4))
            expr = ("+", ("-", term, term), ("*", term, term))
        elif trial % 13 == 0:
            piece = formula(rng, n, 4, 16)
            expr = ("-", piece, ("+", piece, 3))
        verify(tuple(tables), edges, expr)


def focused():
    rows = ((0, -2, 1, 4), (2, 3, 3, -2), (-1, 4, 3, 0), (0, -2, 1, 4))
    other = ((2, 4, 3, -2), (1, 0, -1, 3), (0, 4, 0, 1))
    fixed = ((0, 3, 4, 1), (0, -3, 9, 2))
    a, b, c = field(0, 1), field(1, 1), field(2, 2)
    mixed = ("*", ("-", a, b), ("+", ("*", c, c), b))
    # Both orientations, ties, unused tables and a later filter on a parent
    # already ordered for its own edge.
    ops = ("==", "!=", "<", "<=", ">", ">=", "*")
    for op in ops:
        for x, y in ((rows, other), (other, rows), (rows, fixed), (fixed, other)):
            verify((x, y), ((0, 0, op, 0),), ("*", a, ("+", b, 1)))
            verify((x, y), ((0, 0, op, 0),), ("-", ("*", b, b), a))
            verify((x, y), ((0, 0, op, 0),), 5)
        for second in ops:
            edges = ((0, 0, op, 0), (1, 1, second, 0))
            verify((rows, other, rows), edges, mixed)
            verify((rows, other, fixed), edges, mixed)
            verify((rows, other, rows), ((0, 0, op, 0), (0, 2, second, 2)), mixed)

    # Two different exterior coefficients have proportional signed patterns.
    outside = ("+", ("*", -6, a), ("*", 9, c))
    expr = ("+", ("*", outside, b), ("*", ("*", -2, outside), field(1, 3)))
    verify((other, rows, other), ((0, 0, "!=", 0), (0, 1, ">=", 1)), expr)
    verify((rows, other), ((0, 0, "==", 0),), ("-", ("*", a, b), ("*", b, a)))
    # Sums of the signed column vanish for all keys despite positive counts.
    paired = ((0, 5, 0, 0), (1, 7, 0, 0), (0, -5, 1, 0), (1, -7, 1, 0))
    verify((rows, paired), ((0, 0, "==", 0),), ("*", a, b))
    verify((rows, paired), ((0, 0, "!=", 0),), ("+", ("*", a, b), 3))
    verify((rows, (), other), ((0, 0, "==", 0), (1, 0, "*", 0)), mixed)

    # Reach the exponent, depth and distribution limits in separate formulas.
    def power(k):
        if k == 1:
            return a
        return "*", power(k // 2), power(k - k // 2)

    verify((((0, -1_000_000, 0, 0), (0, 1_000_000, 0, 0)),), (), power(48))
    deep = b
    for _ in range(31):
        deep = ("-", 4, deep)
    verify((other, rows), ((0, 1, "<=", 3),), deep)
    expr = 1
    for i in range(6):
        expr = ("*", expr, ("+", field(i, 1), field((i + 1) % 6, 3)))
    verify((rows[:2],) * 6, tuple((i, 0, ops[i], 1) for i in range(5)), expr)
    verify((other,) * 6, ((0, 0, "*", 0),) * 5, expr)

    # Six choices of distinct fields on opposite sides of the middle edge
    # produce 64 different local monomials and 64 different exterior factors.
    positive = ((2, 4, 5, 7), (1, 5, 3, 6), (3, 2, 2, 4))
    edges = ((0, 0, "<=", 0), (0, 0, ">=", 0), (2, 0, ">=", 0))
    expr = 1
    for i in range(6):
        table, k = divmod(i, 4)
        expr = ("*", expr, ("+", field(table, k), field(table + 2, k)))
    verify((positive,) * 4, edges, expr)

    # Distinct parent keys can select the same proper prefix. Distinct
    # equality buckets can also have equal weighted totals but unequal counts.
    gap = ((2, -3, 2, 1), (3, 7, 4, -2))
    sparse = ((5, -2, 3, 4), (1, -10, 1, -3))
    verify((gap, sparse), ((0, 0, ">", 0),), ("+", ("*", a, b), 3))
    equal_sums = ((2, 1, 0, 0), (3, 4, 0, 0), (2, 3, 0, 0))
    verify((gap, other, equal_sums), ((0, 0, "*", 0), (0, 0, "==", 0)),
           ("+", ("*", a, field(2, 1)), b))


def large_independent():
    # Within each row the signs agree. The two field totals are zero, yet
    # every local product equals a million times the table's ordinal.
    size = 16_384
    tables = tuple(((1_000_000, i, 0, 0), (-1_000_000, -i, 0, 0)) * (size // 2)
                   for i in range(1, 9))
    expr = 1
    for i in range(8):
        expr = ("*", expr, ("*", field(i, 0), field(i, 1)))
    expr = ("+", expr, ("-", field(0, 0), 5))
    expected = (1_000_000**8 * factorial(8) - 5) * size**8
    verify(tables, ((0, 0, "*", 0),) * 7, expr, expected)


def dense_mixed():
    pairs = tuple(((-1, i + 1, 2 * i, 4), (1, -i - 1, 3 - i, -1))
                  for i in range(8))
    edges = ((0, 0, "==", 0), (0, 0, "<=", 0), (1, 0, "!=", 0),
             (2, 0, ">=", 0), (2, 0, "<", 0), (3, 0, ">", 0), (0, 0, "*", 0))
    expr = ("+", ("*", ("-", field(0, 1), field(4, 2)),
                  ("+", field(5, 1), field(6, 3))), ("*", field(2, 1), field(7, 1)))
    # Strict edges force keys -1, -1, -1, 1, -1, 1, -1 on the first
    # seven tables. The free last table gives margins of 14 + 24 and 14 - 24.
    assert brute(pairs, edges, expr) == 28
    copies = 512
    verify(tuple(pair * copies for pair in pairs), edges, expr, 28 * copies**8)


if __name__ == "__main__":
    focused()
    randomized()
    large_independent()
    dense_mixed()
    print("Passed 840 random trees, focused cases and both analytical checks.")
