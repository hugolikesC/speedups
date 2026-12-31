"""Check the input contract, hand totals and joint distribution claims."""

from itertools import combinations, product
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "aligned": 16,
    "reversed": -16,
    "nearzero": 1,
    "skipped": 768,
    "crossed": -252,
    "squared": 24,
    "even": 4,
    "odd": -4,
}


def inspect(expr, tables, used):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < len(tables)
        assert type(b) is int and 0 <= b < 4
        used.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    sa, da, ta = inspect(a, tables, used)
    sb, db, tb = inspect(b, tables, used)
    return 1 + sa + sb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def value(expr, chosen):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return chosen[a][b]
    x, y = value(a, chosen), value(b, chosen)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def total(tables, expr):
    return sum(value(expr, choice) for choice in product(*tables))


def check():
    items = tuple(cases())
    assert items == tuple(cases()) and len(items) == 8
    records = {}
    for case in items:
        assert type(case) is tuple and len(case) == 3
        name, tables, expr = case
        assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
        assert len(name) <= 16 and name not in records
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for rows in tables:
            assert type(rows) is tuple and len(rows) <= 65536
            for row in rows:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert prod(max(1, len(rows)) for rows in tables) <= 4096
        used = set()
        size, depth, terms = inspect(expr, tables, used)
        assert size <= 127 and depth <= 32 and terms <= 256
        assert total(tables, expr) == EXPECTED[name], name

        # Changing every unused field must leave the result intact.
        changed = tuple(
            tuple(tuple(x if (i, k) in used else 999_991 for k, x in enumerate(row))
                  for row in rows)
            for i, rows in enumerate(tables)
        )
        assert total(changed, expr) == EXPECTED[name], name
        records[name] = tables, expr
    assert records.keys() == EXPECTED.keys()

    for left, right, width in (("aligned", "reversed", 1), ("even", "odd", 2)):
        (rows_a,), expr_a = records[left]
        (rows_b,), expr_b = records[right]
        assert expr_a == expr_b
        for fields in combinations(range(4), width):
            a = sorted(tuple(row[k] for k in fields) for row in rows_a)
            b = sorted(tuple(row[k] for k in fields) for row in rows_b)
            assert a == b
    for name in ("aligned", "reversed"):
        (rows,), _ = records[name]
        assert sum(row[0] for row in rows) == sum(row[3] for row in rows) == 0
    tables, (_, first, second) = records["crossed"]
    assert total(tables, first) == total(tables, second) == 0


if __name__ == "__main__":
    check()
