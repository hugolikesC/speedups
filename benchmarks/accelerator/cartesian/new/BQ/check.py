"""Check the arithmetic projection against direct feature decisions."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect_expr(expr, fields):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < 3
        assert type(b) is int and 0 <= b < 4
        fields.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = inspect_expr(a, fields)
    nb, db, tb = inspect_expr(b, fields)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def covered(job, printers, permissions):
    for need, present, allowed in zip(job[1:], printers[1:], permissions + (1,)):
        if need and (not present or not allowed):
            return 0
    return job[0] * printers[0]


def compare(expr, rows):
    job, printers, migration = rows
    before = covered(job, printers, migration[:2])
    after = covered(job, printers, migration[2:])
    value = evaluate(expr, rows)
    assert type(value) is int and value == after - before, rows
    return value


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    for i, stride in enumerate((1, 10, 25)):
        table = tables[i]
        assert type(table) is tuple and len(table) == 1 + (n - 1) // stride
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
            if i < 2:
                assert row[0] > 0 and all(x in (0, 1) for x in row[1:])
            else:
                assert all(x in (0, 1) for x in row) and row[:2] != row[2:]
    fields = set()
    nodes, depth, terms = inspect_expr(expr, fields)
    assert nodes <= 127 and depth <= 32 and 1 <= terms <= 64
    assert len(fields) == 12
    return tables, expr


def check():
    for seed in (0, 15, 73):
        for n in (1, 7, 25, 51):
            tables, expr = validate(seed, n)
            for rows in product(*tables):
                compare(expr, rows)
        validate(seed, 8192)

    # Cover every feature combination, including unchanged permissions.
    _, expr = generate(0, 1)
    outcomes = set()
    for flags in product((0, 1), repeat=10):
        rows = ((3, *flags[:3]), (5, *flags[3:6]), flags[6:])
        outcomes.add(compare(expr, rows))
    assert outcomes == {-15, 0, 15}

    for invalid in (0, -1, 8193, True):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)


if __name__ == "__main__":
    check()
    print("All checks passed.")
