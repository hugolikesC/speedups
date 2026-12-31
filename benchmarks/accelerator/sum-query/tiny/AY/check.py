"""Independent checks for the bounded scalar evaluator."""

from math import prod
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiny import solve


def brute(tables, edges, expr):
    # Decode each integer as a choice in mixed radix. Test predicates only
    # after the entire assignment has been formed.
    chosen = []

    def read(node):
        if type(node) is int:
            return node
        op, a, b = node
        if op == "col":
            return chosen[a][b]
        if op == "+":
            return read(a) + read(b)
        if op == "-":
            return read(a) - read(b)
        return read(a) * read(b)

    signs = {
        "==": (0,), "!=": (-1, 1), "*": (-1, 0, 1),
        "<": (-1,), "<=": (-1, 0), ">": (1,), ">=": (0, 1),
    }
    total = 0
    for code in range(prod(map(len, tables))):
        chosen.clear()
        for table in tables:
            code, pos = divmod(code, len(table))
            chosen.append(table[pos])
        for i, (p, a, test, b) in enumerate(edges, 1):
            x = chosen[p][a]
            y = chosen[i][b]
            if (x > y) - (x < y) not in signs[test]:
                break
        else:
            total += read(expr)
    return total


def size(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, a, b = expr
    na, da, ta = size(a)
    nb, db, tb = size(b)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


def check(tables, edges, expr, known=None):
    assert 1 <= len(tables) <= 8 and len(tables) == len(edges) + 1
    assert max(map(len, tables)) <= 128 and prod(map(len, tables)) <= 4096
    nodes, depth, terms = size(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    expected = brute(tables, edges, expr)
    if known is not None:
        assert expected == known
    answer = solve(tables, edges, expr)
    assert type(answer) is int and answer == expected, (tables, edges, expr, expected, answer)


def boundaries():
    a = (-1, 3, -1000000, 8)
    b = (0, -2, 1000000, 7)
    c = (1, 5, 0, -9)
    x = ("col", 0, 1)
    y = ("col", 1, 1)
    free = (0, 0, "*", 0)
    check(((),), (), 12, 0)
    check(((a,), (), (b,)), (free, free), -3, 0)
    check(((a, a), (b, c)), (free,), -7, -28)
    check(((a, b), (c,)), ((0, 0, "==", 0),), 3, 0)
    check(((a, b, c),), (), ("*", x, x), 38)
    check(((a, b, c),), (), ("-", -5, x), -21)
    check(((a, b), (c, a)), (free,), ("-", y, x), 14)
    check(((a, b), (c, a)), (free,), ("-", x, y), -14)
    check(((a, b), (c, a)), (free,), ("-", ("*", y, x), ("*", x, y)), 0)
    check(((a, b) * 64, (c, a) * 16), (free,), ("*", x, y), 8192)
    check(((a,) * 128, (a,) * 32), ((0, 2, "==", 2),), 1, 4096)

    independent = ((a, b),) * 7 + ((b, c),)
    check(independent, (free,) * 7, 6, 1536)
    check(independent, (free,) * 7, ("col", 7, 1), 384)
    check(independent, (free,) * 7, x, 128)
    check(independent, (free,) * 7, ("-", ("col", 7, 1), x), 256)

    for op in ("==", "!=", "<", ">", "<=", ">=", "*"):
        for left in ((a,), (b,), (c,), (a, b, b, c)):
            for right in ((b,), (a, b, c, c)):
                edge = ((0, 0, op, 0),)
                for formula in (1, x, y, ("*", x, y), ("-", x, y), ("-", y, x),
                                ("+", x, y), ("*", y, y), ("-", y, ("col", 1, 3))):
                    check((left, right), edge, formula)

    # Reuse a tail reduction under the same key while prefix operands change.
    roots = (a, (-1, -4, 7, -6), b, c, a)
    z = ("col", 2, 1)
    prefix = ("+", x, y)
    for op in ("==", "!=", "<", ">", "<=", ">=", "*"):
        edges = (free, (0, 0, op, 0))
        for expr in (1, prefix, z, ("-", z, prefix), ("-", prefix, z),
                     ("*", prefix, z), ("+", z, prefix), ("*", z, z),
                     ("-", z, ("col", 2, 3)), ("+", ("*", z, x), ("*", z, y))):
            check((roots, (a, b, c), (a, b, b, c)), edges, expr)

    for op in ("+", "-", "*"):
        for lhs in (-3, 0, x):
            for rhs in (-2, 0, x, ("col", 0, 2)):
                check(((a, b, c),), (), (op, lhs, rhs))

    # Six differences and 36 other factors reach all three formula limits.
    factors = [("-", x, y)] * 6 + [("col", 0, 2)] * 10
    while len(factors) > 1:
        factors = [("*", factors[i], factors[i + 1]) for i in range(0, len(factors), 2)]
    expr = factors[0]
    for i in range(26):
        expr = ("*", expr, ("col", i % 2, 2))
    assert size(expr) == (95, 32, 64)
    check(((a, b), (a, b)), (free,), expr)
    check(((a,), (b,)), (free,), expr)
    check(((a, b), (b,), (a, b, c)), (free, (1, 0, ">=", 0)), expr)


def randomized():
    rng = Random(629144)
    comparisons = ("==", "!=", "<", "<=", ">", ">=", "*")
    values = (-1000000, -2, -1, 0, 0, 1, 2, 1000000)
    for case in range(512):
        n = rng.randrange(1, 9)

        def tree(depth):
            if depth == 0 or rng.randrange(4) == 0:
                if rng.randrange(3) == 0:
                    return rng.choice(values)
                return ("col", rng.randrange(n), rng.randrange(4))
            op = rng.choice(("+", "-", "*"))
            lhs = tree(depth - 1)
            rhs = lhs if rng.randrange(5) == 0 else tree(depth - 1)
            return op, lhs, rhs

        tables = []
        budget = 96
        for i in range(n):
            length = rng.randint(1, min(4, budget))
            budget //= length
            table = [tuple(rng.choice(values) for _ in range(4)) for _ in range(length)]
            if rng.randrange(3) == 0:
                table[-1] = table[0]
            tables.append(tuple(table))
        if case % 17 == 0:
            tables[rng.randrange(n)] = ()
        edges = []
        for i in range(1, n):
            parent = rng.randrange(i)
            a, b = rng.randrange(4), rng.randrange(4)
            choices = comparisons
            if case % 2 == 0 and all(tables):
                # Ensure a complete surviving path through the first rows.
                x, y = tables[parent][0][a], tables[i][0][b]
                if x == y:
                    choices = ("==", "<=", ">=", "*")
                elif x < y:
                    choices = ("<", "<=", "!=", "*")
                else:
                    choices = (">", ">=", "!=", "*")
            edges.append((parent, a, rng.choice(choices), b))
        check(tuple(tables), tuple(edges), tree(3))


if __name__ == "__main__":
    boundaries()
    randomized()
