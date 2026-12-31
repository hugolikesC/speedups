"""Validate all eight fixtures and compare enumeration with hand totals."""

from itertools import product
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(expr, sources):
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
    na, da, ta = shape(a, sources)
    nb, db, tb = shape(b, sources)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(expr, pick):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return pick[a][b]
    x, y = evaluate(a, pick), evaluate(b, pick)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def main():
    expected = {
        "masked": 3 * (7 - 2),
        "empty": 0,
        "constant": 6 * 7,
        "expanded": -3 * 5 * 3,
        "centered": 5 * (6 - 1),
        "correlated": 3 * (2 * 6 - 5 * 4),
        "revived": -1 * 4 * 15,
        "interleaved": 16 * 999996 * 999992 * 999988 * 999984,
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and 1 <= len(label) <= 32
        assert label.isascii() and label.isalpha() and label.islower()
        assert label not in seen
        seen.add(label)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        bound = prod(max(1, len(table)) for table in tables)
        assert bound <= 4096
        nodes, depth, terms = shape(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        if label == "interleaved":
            assert terms == 256 and bound == 4096
        answer = sum(evaluate(expr, pick) for pick in product(*tables))
        assert answer == expected[label], (label, answer)
    assert seen == set(expected)
    print("All eight exhaustive totals and structural bounds passed")


if __name__ == "__main__":
    main()
