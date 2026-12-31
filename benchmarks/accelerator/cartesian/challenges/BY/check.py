"""Compare complete enumeration with hand-derived multiplicities."""

from collections import Counter
from itertools import product
from math import prod
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "swapped": 3 * (2 + 2 - 1) - 3 * (2 - 1 - 1),
    "replicas": 1 * 2 * 3 * (-3 - 1) * 4,
    "joint": 6 * 2 - 6 * (-2),
    "spread": 5 * (4 - 2) * 3**2,
    "scaled": (2 * 3 + 1 * 6) * (5 - 2) ** 2,
    "oddpower": (2 * 2 - 1 * 1) * 1999999**7,
    "late": (64 * 5) * (33 - 31),
    "eightfold": 4**4 * 10 * 6 * 8 * 10,
}


def shape(node, width):
    if type(node) is int:
        assert -1000000 <= node <= 1000000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < width
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    n, d, t = shape(a, width)
    m, h, u = shape(b, width)
    return 1 + n + m, 1 + max(d, h), t * u if op == "*" else t + u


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
    assert op == "*"
    return x * y


def main():
    samples = tuple(cases())
    assert len(samples) == 8 and samples == tuple(cases())
    names = set()
    for case in samples:
        assert type(case) is tuple and len(case) == 3
        name, tables, expr = case
        assert type(name) is str and name.isascii() and name.isalpha()
        assert name.islower() and len(name) <= 16 and name not in names
        names.add(name)
        assert type(tables) is tuple and 2 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and 1 <= len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
        assert prod(max(1, len(t)) for t in tables) <= 4096
        assert all(set(t) == set(tables[0]) for t in tables)
        assert any(Counter(t) != Counter(tables[0]) for t in tables)
        nodes, depth, terms = shape(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        if name == "eightfold":
            assert terms == 256 and prod(map(len, tables)) == 4096
        total = sum(evaluate(expr, rows) for rows in product(*tables))
        assert total == EXPECTED[name], (name, total, EXPECTED[name])
    assert names == EXPECTED.keys()
    print("All eight multiplicity cases matched their hand totals.")


if __name__ == "__main__":
    main()
