"""Check every algebra tree and directly enumerate the bounded row choices."""

import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(node, width, sources):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, left, right = node
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < width
        assert type(right) is int and 0 <= right < 4
        sources.add(left)
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = validate(left, width, sources)
    nb, db, tb = validate(right, width, sources)
    return na + nb + 1, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return rows[left][right]
    a = evaluate(left, rows)
    b = evaluate(right, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def check():
    known = {
        "offsets": 4 * 5,
        "twins": 4 + 4,
        "shared": 8 * 4,
        "mirrored": (4 + 1 + 1 + 3) * (3 - 2),
        "margins": 2 * 8 - 2 * (-8),
        "spaced": 4 * 3**6 * (2_000_000**4 - 1),
        "areas": 1 - 6 - 4,
        "quartic": 8 * 12,
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 24 and label not in seen
        seen.add(label)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert prod(max(1, len(t)) for t in tables) <= 4096
        sources = set()
        nodes, depth, terms = validate(expr, len(tables), sources)
        assert nodes <= 127 and depth <= 32 and terms <= 256
        assert len(sources) >= 2
        if label == "quartic":
            assert terms == 256
        total = sum(evaluate(expr, rows) for rows in product(*tables))
        assert total == known[label], (label, total, known[label])
    assert seen == set(known)


if __name__ == "__main__":
    check()
    print("All eight exact totals verified")
