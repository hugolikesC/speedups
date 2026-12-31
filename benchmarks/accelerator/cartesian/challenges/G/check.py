"""Validate the syntax and compare row-by-row results with algebraic totals."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "reordered": -2 * 5 * (-3),
    "opposites": -2 * (3 * 5 + 2 * 19 - 2 * (-1) * 5),
    "exponents": (-10 + 15 - 10) * (-3 + 1),
    "determinant": 4 * 10 ** 2,
    "revived": 3 * (-2) * 4 - 7 * 6,
    "cube": 0,
    "residue": 4 * (-1 + 2 + 1),
    "binomial": -128 * 420 ** 8,
}


def shape(expr, table_count):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        assert type(x) is int and 0 <= x < table_count
        assert type(y) is int and 0 <= y < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nx, dx, tx = shape(x, table_count)
    ny, dy, ty = shape(y, table_count)
    terms = tx * ty if op == "*" else tx + ty
    return 1 + nx + ny, 1 + max(dx, dy), terms


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    left = evaluate(a, rows)
    right = evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def main():
    examples = tuple(cases())
    assert len(examples) == 8 and examples == tuple(cases())
    seen = set()
    for case in examples:
        assert type(case) is tuple and len(case) == 3
        label, tables, expr = case
        assert type(label) is str and re.fullmatch(r"[a-z]{1,24}", label)
        assert label not in seen
        seen.add(label)
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        assert prod(max(1, len(table)) for table in tables) <= 4096
        nodes, depth, terms = shape(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and terms <= 256
        if label == "binomial":
            assert nodes == 127 and terms == 256

        values = tuple(evaluate(expr, rows) for rows in product(*tables))
        assert sum(values) == EXPECTED[label], (label, sum(values), EXPECTED[label])
        if label == "binomial":
            assert values.count(0) == values.count(-(420 ** 8)) == 128
        if label == "cube":
            assert all(value == 0 for value in values)
        if label == "residue":
            assert values == (-1, 2, 1) * 4
    assert seen == set(EXPECTED)
    print("All eight cases passed syntax, size and exact enumeration checks.")


if __name__ == "__main__":
    main()
