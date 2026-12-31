"""Check expression shapes independently of exhaustive numerical evaluation."""

import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(expr, sources):
    # Retain every distributed variable list, ignoring signs and coefficients.
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, ((),)
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < sources
        assert type(b) is int and 0 <= b < 4
        return 1, 1, ((4 * a + b,),)
    assert op in ("+", "-", "*")
    na, da, left = shape(a, sources)
    nb, db, right = shape(b, sources)
    if op == "*":
        terms = tuple(tuple(sorted(x + y)) for x in left for y in right)
    else:
        terms = left + right
    return 1 + na + nb, 1 + max(da, db), terms


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = evaluate(a, rows), evaluate(b, rows)
    if op == "-":
        return x - y
    return x + y if op == "+" else x * y


def check():
    expected = {
        "minors": 362_880,
        "binomial": 2_000_000**8 + 512,
        "conjugates": 5 * 7**4,
        "permutation": 0,
        "contrasts": 69,
        "depth": 2**49 + 256,
        "constant": -1152 * 4096,
        "split": 256,
    }
    samples = tuple(cases())
    assert len(samples) == 8 and samples == tuple(cases())
    for sample in samples:
        assert type(sample) is tuple and len(sample) == 3
        label, tables, expr = sample
        assert type(label) is str and label.isascii() and label.islower() and label in expected
        assert type(tables) is tuple and 1 <= len(tables) <= 8
        assert prod(max(1, len(table)) for table in tables) <= 4096
        for table in tables:
            assert type(table) is tuple and len(table) <= 65536
            for row in table:
                assert type(row) is tuple and len(row) == 4
                assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        nodes, depth, terms = shape(expr, len(tables))
        assert nodes <= 127 and depth <= 32 and len(terms) == 256
        if label in ("minors", "split"):
            assert len(set(terms)) == 256
        if label == "binomial":
            assert len(set(terms)) == 9
        if label == "depth":
            assert (nodes, depth, max(map(len, terms))) == (127, 32, 56)
        actual = sum(evaluate(expr, rows) for rows in product(*tables))
        assert actual == expected.pop(label), (label, actual)
    assert not expected


if __name__ == "__main__":
    check()
    print("All eight 256-term checks passed")
