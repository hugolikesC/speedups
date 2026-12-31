"""Check each expression by substituting every physical row choice."""

from itertools import product
from math import prod
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dimensions(expr, sources):
    # Count every syntactic occurrence, including shared subtrees.
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str and op in ("col", "+", "-", "*")
    if op == "col":
        assert type(a) is int and 0 <= a < sources
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    na, da, ta = dimensions(a, sources)
    nb, db, tb = dimensions(b, sources)
    return na + nb + 1, max(da, db) + 1, ta * tb if op == "*" else ta + tb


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
    return x * y


def check():
    expected = {
        "same_row": 4 * 2**64,
        "two_draws": 0,
        "paired_columns": -4 * 3**32,
        "fourth_gap": 4 * 16**8,
        "mixed_roles": 26 * (2**17 - 1) - 8 * (1 + 2 * 3**17),
        "signed_residue": 2**61 + 6,
        "crossed_pairs": 2 * 20**8,
        "eight_draws": (258 * 257)**4,
    }
    batch = tuple(cases())
    assert batch == tuple(cases()) and len(batch) == 8
    sizes = {}
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z_]{1,30}", label)
        assert label not in sizes
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        if label in ("same_row", "two_draws", "fourth_gap", "crossed_pairs"):
            assert tables[0] is tables[1]
        if label == "eight_draws":
            assert all(table is tables[i % 2] for i, table in enumerate(tables))
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        combinations = prod(max(1, len(t)) for t in tables)
        nodes, depth, terms = dimensions(expr, len(tables))
        assert combinations <= 4096 and nodes <= 127 and depth <= 32 and terms <= 256
        sizes[label] = (combinations, nodes, depth, terms)
        result = sum(evaluate(expr, rows) for rows in product(*tables))
        assert type(result) is int and result == expected[label], (label, result)
    assert sizes.keys() == expected.keys()
    assert tuple(map(max, zip(*sizes.values()))) == (4096, 127, 32, 256)
    print("All eight exact sums and all input limits verified.")


if __name__ == "__main__":
    check()
