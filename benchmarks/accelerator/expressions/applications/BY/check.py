"""Check sample structure and compare quote eligibility and invoices."""

from itertools import product
from math import prod
from operator import eq, ge, le
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < 5
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    ln, ld, lt = shape(left)
    rn, rd, rt = shape(right)
    return 1 + ln + rn, 1 + max(ld, rd), lt * rt if op == "*" else lt + rt


def validate(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 4
    assert args == generate(seed, n)
    tables, edges, group, expr = args
    assert type(tables) is tuple and len(tables) == 5
    assert type(group) is int and group == 0
    for table, divisor in zip(tables, (1, 2, 8, 8, 4)):
        assert type(table) is tuple and len(table) == (n + divisor - 1) // divisor
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    assert type(edges) is tuple and len(edges) == 4
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert all(type(x) is int for x in (p, a, b))
        assert 0 <= p < child and 0 <= a < 4 and 0 <= b < 4
        assert type(op) is str and op in ("==", "<=", ">=")
    assert edges == ((0, 0, "==", 0), (0, 1, ">=", 0),
                     (0, 2, "<=", 0), (3, 3, "==", 0))
    nodes, depth, terms = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms == 12

    jobs, paper, presses, binders, covers = tables
    stocks = {p[0] for p in paper}
    families = {c[0] for c in covers}
    minimum = min(p[0] for p in presses)
    capacity = max(b[0] for b in binders if b[3] in families)
    assert all(stock in stocks and run >= minimum and leaves <= capacity
               for stock, run, leaves, _ in jobs)
    return args


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def invoice(job, paper, press, binding, cover):
    stock, run, sheets, price = job
    if stock != paper[0] or press[0] > run or binding[0] < sheets:
        return None
    if cover[0] != binding[3]:
        return None
    # Invoice one copy, then add the costs paid only once for the whole job.
    per_copy = sheets * (paper[1] + 2 * press[1])
    per_copy += 10 * (binding[1] + cover[1] + cover[2])
    once = 10 * (paper[3] + press[3] + binding[2] + cover[3])
    once += (paper[2] + press[2]) * paper[1]
    return 10 * run * price - run * per_copy - once


def compare(tables, edges, group, expr):
    assert prod(map(len, tables)) <= 10000
    operators = {"==": eq, "<=": le, ">=": ge}
    totals = {}
    for rows in product(*tables):
        expected = invoice(*rows)
        valid = all(operators[op](rows[p][a], rows[i][b])
                    for i, (p, a, op, b) in enumerate(edges, 1))
        assert valid == (expected is not None)
        if valid:
            margin = evaluate(expr, rows)
            assert type(margin) is int and margin == expected
            key = rows[0][group]
            count, total = totals.get(key, (0, 0))
            totals[key] = count + 1, total + margin
    return totals


def main():
    for seed in (0, 1, 2, 23):
        for n in (1, 4, 9, 17):
            args = validate(seed, n)
            assert compare(*args)

    _, edges, group, expr = validate(7, 8192)
    assert generate(1, 17) != generate(2, 17)
    # Exactly on both limits, plus one incompatible offer of each type.
    boundary = (
        ((7, 25, 48, 750),),
        ((7, 13, 3, 200), (8, 13, 3, 200)),
        ((25, 22, 5, 550), (26, 22, 5, 550)),
        ((48, 80, 250, 3), (47, 80, 250, 3)),
        ((3, 20, 12, 100), (4, 20, 12, 100)),
    )
    assert compare(boundary, edges, group, expr) == {7: (1, 79996)}
    losses = (((7, 25, 48, 430),) * 2,) + boundary[1:]
    assert compare(losses, edges, group, expr) == {7: (2, -8)}
    for bad in (0, 8193):
        try:
            generate(2, bad)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")
    print("All print quote checks passed.")


if __name__ == "__main__":
    main()
