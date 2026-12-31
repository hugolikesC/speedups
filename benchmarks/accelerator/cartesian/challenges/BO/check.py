"""Check structure, omitted sources and exact sums by direct enumeration."""

import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect(expr, arity):
    # Track tables present in some terms and in every term before cancellation.
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1, set(), set()
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < arity
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1, {a}, {a}
    assert op in ("+", "-", "*")
    na, da, ta, some_a, all_a = inspect(a, arity)
    nb, db, tb, some_b, all_b = inspect(b, arity)
    if op == "*":
        terms = ta * tb
        common = all_a | all_b
    else:
        terms = ta + tb
        common = all_a & all_b
    return 1 + na + nb, 1 + max(da, db), terms, some_a | some_b, common


def value(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    a = value(x, rows)
    b = value(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def check():
    expected = {
        "unequal": 3 * 7 + 2 * 12,
        "duplicates": 3 * (1 * 12 - 8 * 7),
        "overlap": 200 - 72 - 30 - 48,
        "vanished": 7 * 1 * 6,
        "balanced": 3 * 4 - 2 * 6,
        "empty": 0,
        "wide": -2 * (6 * 10**24 + 2),
        "lattice": (5 * 3) ** 4,
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        name, tables, expr = case
        assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
        assert name not in seen and name in expected
        seen.add(name)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
        size = prod(max(1, len(t)) for t in tables)
        assert size <= 4096
        nodes, depth, terms, some, common = inspect(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        assert any(len(tables[i]) != 1 for i in some - common)
        if name == "lattice":
            assert (size, terms, len(some - common)) == (4096, 256, 8)
        direct = sum(value(expr, rows) for rows in product(*tables))
        assert type(direct) is int and direct == expected[name], (name, direct)
    assert seen == set(expected)


if __name__ == "__main__":
    check()
    print("Eight exact sums and all input bounds verified.")
