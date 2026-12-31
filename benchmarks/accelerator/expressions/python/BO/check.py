"""Small exhaustive comparisons and independent large integer identities."""

import operator
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


RELATIONS = {
    "==": operator.eq, "<": operator.lt, "<=": operator.le, ">": operator.gt,
    ">=": operator.ge, "!=": operator.ne, "*": lambda a, b: True,
}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def col(i, k):
    return "col", i, k


def evaluate(expr, selection):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return selection[x][y]
    return ARITHMETIC[op](evaluate(x, selection), evaluate(y, selection))


def exhaustive(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 1024
    totals = {}
    for rows in product(*tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not RELATIONS[op](rows[p][a], rows[i][b]):
                break
        else:
            k = rows[0][group]
            n, value = totals.get(k, (0, 0))
            totals[k] = n + 1, value + evaluate(expr, rows)
    return tuple((k, *totals[k]) for k in sorted(totals))


def verify(actual, expected):
    assert type(actual) is tuple
    for entry in actual:
        assert type(entry) is tuple and len(entry) == 3
        assert all(type(value) is int for value in entry)
        assert entry[1] > 0
    assert actual == expected, (actual, expected)


def check(query, known=None):
    expected = exhaustive(*query)
    if known is not None:
        assert expected == known, (known, expected)
    result = solve(*query)
    verify(result, expected)
    return result, expected


def orientation():
    root = ((11, 0, 3, -3),)
    child = ((9, 8, 5, -2), (9, 8, 7, 0), (9, 8, 11, 0), (9, 8, -13, 3))
    correct = {"<": (1, -13), "<=": (3, 5), ">": (1, 5), ">=": (3, 23),
               "==": (2, 18), "!=": (2, -8), "*": (4, 10)}
    for op, (count, total) in correct.items():
        check(((root, child), ((0, 1, op, 3),), 3, col(1, 2)), ((-3, count, total),))
    # Only one of the rows carrying label 7 matches. The answers sum to zero.
    left = ((1, 7, 0, 0), (-1, 7, 0, 0), (9, -2, 0, 0))
    right = ((1, 6, -4, 0), (1, -6, 4, 0))
    check(((left, right), ((0, 0, "==", 0),), 1, col(1, 1)), ((7, 2, 0),))
    check(((left, right), ((0, 3, "!=", 3),), 1, 5), ())
    check(((left, right), ((0, 0, ">", 0),), 1, -3), ((-2, 2, -6),))


def transitions():
    # Exercise both choices of which side to sort, including missing keys,
    # empty prefixes, ties, duplicated inputs and endpoints beyond both ends.
    parents = tuple((k, 2 * k, 5, k % 3) for k in (-1, 1, -5, 5, -2, 0, 2, 2))
    children = tuple((-k, 3, k, k + 4) for k in (0, -1, 1, 1, 3, -4))
    formula = ("*", ("+", col(0, 1), col(1, 3)), ("-", col(1, 2), col(0, 0)))
    for p in (1, 2, 4, 8):
        for c in (1, 3, 6):
            for op in RELATIONS:
                check(((parents[:p], children[:c]), ((0, 0, op, 2),), 3, formula))

    # Signed proportional requests can share one child sum.
    part = ("+", col(1, 1), col(1, 3))
    expr = ("-", ("*", col(0, 0), part), ("*", ("*", 2, col(0, 1)), part))
    check(((parents, children), ((0, 0, "<=", 2),), 3, expr))

    # The three differently numbered columns become equal on the chain.
    edges = ((0, 0, "==", 2), (1, 2, "==", 0))
    expr = ("-", ("*", ("+", col(0, 0), col(2, 0)), col(1, 3)),
            ("*", 2, ("*", col(1, 2), col(1, 3))))
    answer, _ = check(((parents, children, parents), edges, 3, expr))
    assert answer and all(total == 0 for _, _, total in answer)


def random_query(seed):
    rng = Random(seed)
    n = 1 + seed % 8
    tables, edges = [], []
    for i in range(n):
        first = [rng.randint(-3, 3) for _ in range(4)]
        if i:
            parent = rng.randrange(i)
            a, b = rng.randrange(4), rng.randrange(4)
            op = rng.choice(tuple(RELATIONS))
            edges.append((parent, a, op, b))
            # In most trials make the first selection feasible at every level.
            if seed % 5 and op != "*":
                delta = {"==": 0, "<": 1, "<=": 0, ">": -1, ">=": 0, "!=": 1}
                first[b] = tables[parent][0][a] + delta[op]
        rows = [tuple(first)]
        for _ in range(rng.randrange(3 if n <= 6 else 2)):
            if rng.randrange(4) == 0:
                rows.append(rows[0])
            else:
                rows.append(tuple(rng.choice((-1_000_000, -2, -1, 0, 1, 2, 1_000_000))
                                  for _ in range(4)))
        tables.append(tuple(rows))
    if seed % 23 == 0:
        tables[rng.randrange(n)] = ()

    def tree(depth):
        if depth == 0 or rng.randrange(6) == 0:
            if rng.randrange(4) == 0:
                return rng.choice((-1_000_000, -3, -1, 0, 1, 2, 1_000_000))
            return col(rng.randrange(n), rng.randrange(4))
        return rng.choice(("+", "-", "*", "*")), tree(depth - 1), tree(depth - 1)

    x, y = col(0, rng.randrange(4)), col(n - 1, rng.randrange(4))
    formula = tree(3)
    style = seed % 13
    if style == 0:
        formula = rng.randint(-4, 4)
    elif style == 1:
        formula = y
    elif style == 2:
        formula = ("-", formula, formula)
    elif style == 3:
        formula = ("*", ("*", x, x), ("-", y, 4))
    elif style == 4:
        formula = ("*", ("+", formula, x), ("-", y, x))
    elif style == 5:
        part = ("-", ("*", -6, x), ("*", 9, y))
        formula = ("+", ("*", part, formula), ("*", -2, part))
    elif style == 6:
        for i in range(n):
            formula = ("+", ("*", formula, col(i, 2)), col(i, 3))
    return tuple(tables), tuple(edges), rng.randrange(4), formula


def balanced(items):
    if len(items) == 1:
        return items[0]
    mid = len(items) // 2
    return "*", balanced(items[:mid]), balanced(items[mid:])


def multiplicity():
    # All physical rows are different, but the last field may be irrelevant.
    rows = tuple((j % 3, j % 4, j % 2, j) for j in range(256))
    for selected in range(1, 5):
        formula = balanced([col(0, k) for k in range(selected)])
        check(((rows,), (), 0, formula))
    # A repetitive sample followed by mostly distinct keys must remain exact.
    shifted = rows[:1] * 64 + rows[64:]
    check(((shifted,), (), 3, ("-", col(0, 1), col(0, 2))))
    check(((shifted,), (), 0, ("*", col(0, 2), col(0, 3))))

    pair = ((0, -5, 7, 2), (1, 3, -9, -2))
    full = pair * 128
    edges = ((0, 1, "<=", 0), (0, 2, ">=", 2))
    formula = ("*", col(0, 3), ("+", col(1, 1), col(2, 3)))
    check(((full, pair, pair), edges, 0, formula))
    # Child routing, a group and an expression all use different fields.
    check(((rows, pair, pair), edges, 0, formula))
    check(((pair, rows), ((0, 0, "!=", 2),), 3, col(1, 0)))
    check(((pair, rows), ((0, 0, "*", 2),), 3, col(1, 0)))
    # Several affine requests share the same column of an independent child.
    combo = ("+", ("*", col(0, 0), ("-", col(1, 1), col(1, 2))),
             ("*", col(0, 2), ("+", col(1, 1), 4)))
    check(((pair, rows), ((0, 1, "*", 2),), 0, combo))
    free = ((0, 0, "*", 0), (1, 0, "*", 0))
    check(((pair, rows, pair[:1]), free, 0, ("*", col(1, 1), col(2, 0))))


def limits():
    rows = ((-1_000_000, 3, -7, -1), (999_999, -5, 9, 0))
    for i in range(8):
        tables = (rows,) * i + ((),) + (rows,) * (7 - i)
        check((tables, ((0, 0, "*", 0),) * 7, 1, 1), ())
    # A balanced 95-node tree and a depth-32 tree.
    check(((rows,), (), 3, balanced([col(0, 0)] * 47 + [col(0, 1)])))
    deep = col(0, 2)
    for k in range(31):
        deep = ("*", deep, col(0, k % 4))
    check(((rows,), (), 1, deep))

    # Expand 64 terms. The left and right factors live on opposite
    # sides of a cut, each side containing two tables.
    expr = balanced([("+", col(j // 3, j % 3), col(2 + j // 3, j % 3))
                     for j in range(6)])
    for op in RELATIONS:
        check(((rows,) * 4, ((0, 3, "==", 3), (0, 2, op, 2),
                             (2, 0, "!=", 1)), 3, expr))

    # A star has one independent row choice per table.
    copies = 512
    row = (-7, 11, 1_000_000, -1_000_000)
    tables = ((row,) * copies,) * 8
    query = tables, ((0, 0, "*", 0),) * 7, 0, balanced([col(i, 2) for i in range(8)])
    count = copies ** 8
    assert count > 2**64
    verify(solve(*query), ((-7, count, count * 10**48),))

    # Equalities force the same sign down the entire chain. Linear terms
    # cancel within the label while the product survives.
    block = ((0, 0, 1_000_000, -97), (1, 1, -1_000_000, -97)) * 256
    edges = tuple((j, 0, "==", 1) for j in range(7))
    formula = ("+", ("*", col(0, 2), col(7, 2)), col(4, 2))
    count = 2 * 256**8
    assert count > 2**64
    verify(solve((block,) * 8, edges, 3, formula), ((-97, count, count * 10**12),))

    # Each pair of inclusive bounds contributes two choices of signs.
    # The independent fifth child cancels in the sum but doubles the count.
    half = 256
    signs = ((-1, 0, 0, 0), (1, 0, 0, 0)) * half
    edges = tuple((0, 0, op, 0) for op in ("<=", ">=", "!=", "==", "*", "<=", ">="))
    expr = ("+", ("*", col(0, 0), col(3, 0)), ("+", col(5, 0), col(6, 0)))
    count = half * (2 * half**2)**2 * half**2 * (2 * half)
    assert count > 2**64
    verify(solve((signs,) * 8, edges, 0, expr), ((-1, count, -count), (1, count, 0)))


def main():
    orientation()
    transitions()
    multiplicity()
    saved = []
    for seed in range(640):
        case = random_query(seed)
        try:
            saved.append(check(case))
        except AssertionError as error:
            raise AssertionError((seed, case)) from error
    # Repeating all rows of any one table scales both answers by the same
    # factor. Choose interior nodes as well as leaves and reverse row order.
    for seed in range(1, 41):
        tables, edges, group, expr = random_query(seed)
        index = (seed // 3) % len(tables)
        enlarged = list(tables)
        enlarged[index] = tables[index][::-1] * 256
        scaled = tuple((k, n * 256, t * 256) for k, n, t in saved[seed][1])
        verify(solve(tuple(enlarged), edges, group, expr), scaled)
    limits()
    for previous, expected in saved:
        verify(previous, expected)
    print("Passed 640 seeded cases, 84 boundary grids, multiplicities, "
          "orientation, expression limits and large counts.")


if __name__ == "__main__":
    main()
