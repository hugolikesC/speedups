"""Check the syntax and sum the value once per physical row choice."""

import sys
from itertools import product
from math import prod
from operator import add, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

# Each pair records the combination count and the hand-derived total.
EXPECTED = {
    "triplicate": (3, 21),
    "negative": (24, -24_000_000),
    "missing": (0, 0),
    "subtraction": (30, 360),
    "cancel": (8, 0),
    "deep": (24, 120),
    "expanded": (4096, -2_949_120),
    "wide": (32, -32 * 10**384),
}
OPS = {"+": add, "-": sub, "*": mul}


def shape(expr, sources):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1, 0
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < sources and 0 <= b < 4
        return 1, 1, 1, 1
    assert op in OPS
    n, d, t, c = shape(a, sources)
    m, e, u, k = shape(b, sources)
    terms = t * u if op == "*" else t + u
    return n + m + 1, max(d, e) + 1, terms, c + k


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    return OPS[op](evaluate(a, rows), evaluate(b, rows))


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    results = {}
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 20 and label not in results
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert prod(max(1, len(t)) for t in tables) <= 4096
        nodes, depth, terms, columns = shape(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256 and columns == 0

        count = total = 0
        for rows in product(*tables):
            count += 1
            total += evaluate(expr, rows)
        results[label] = count, total

    assert results == EXPECTED, results
    print("All eight cases passed exhaustive evaluation")


if __name__ == "__main__":
    main()
