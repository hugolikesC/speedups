"""Validate syntax and compare all eight totals with independent enumeration."""

from collections import Counter
from itertools import product
from math import prod
from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


ANSWERS = {
    "shared": 60,
    "separate": 36,
    "correlated": 32,
    "woven": -150,
    "negative": -72,
    "binomial": 514 * 8**8,
    "deep": 3_000_000 - 2 * 10**186,
    "sixfold": 47_104,
}
OPS = {"+": add, "-": sub, "*": mul}


def shape(expr, tables, uses, literals):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        literals[expr] += 1
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        assert type(x) is int and 0 <= x < len(tables)
        assert type(y) is int and 0 <= y < 4
        uses[x] += 1
        return 1, 1, 1
    assert op in OPS
    a, h, u = shape(x, tables, uses, literals)
    b, k, v = shape(y, tables, uses, literals)
    return 1 + a + b, 1 + max(h, k), u * v if op == "*" else u + v


def evaluate(expr, chosen):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return chosen[left][right]
    return OPS[op](evaluate(left, chosen), evaluate(right, chosen))


def check(case):
    assert type(case) is tuple and len(case) == 3
    name, tables, expr = case
    assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    combinations = prod(max(1, len(t)) for t in tables)
    assert combinations <= 4096
    uses, literals = Counter(), Counter()
    nodes, depth, terms = shape(expr, tables, uses, literals)
    assert max(uses.values()) >= 2 and max(literals.values()) >= 2
    assert nodes <= 127 and depth <= 32 and terms <= 256
    if name == "binomial":
        assert nodes == 127 and terms == 256
    if name == "deep":
        assert depth == 32
    if name == "sixfold":
        assert combinations == 4096
    total = sum(evaluate(expr, rows) for rows in product(*tables))
    assert total == ANSWERS[name], (name, total)
    return name


if __name__ == "__main__":
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    assert {check(case) for case in batch} == set(ANSWERS)
    print("All eight exact sums and structural bounds passed")
