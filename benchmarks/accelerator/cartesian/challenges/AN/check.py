"""Validate all fixtures and compare direct evaluation with hand calculations."""

from itertools import product
from math import prod
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "doubleminus": 31,
    "constants": -54,
    "rightnested": -23,
    "leftnested": 13,
    "negatedproduct": 88,
    "square": 0,
    "deepchain": -16 * 1024,  # The innermost value ends up reduced by 14.
    "signedproduct": -(2000001**8),
}


def shape(expr, count):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < count
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    ln, ld, lt = shape(left, count)
    rn, rd, rt = shape(right, count)
    terms = lt * rt if op == "*" else lt + rt
    return ln + rn + 1, 1 + max(ld, rd), terms


def validate(case):
    assert type(case) is tuple and len(case) == 3
    label, tables, expr = case
    assert type(label) is str and re.fullmatch(r"[a-z]{1,25}", label)
    assert type(tables) is tuple and 1 <= len(tables) <= 8
    for table in tables:
        assert type(table) is tuple and len(table) <= 65536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert prod(max(1, len(t)) for t in tables) <= 4096
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 127 and depth <= 32 and terms <= 256
    if label == "deepchain":
        assert depth == 32 and prod(map(len, tables)) == 4096
    if label == "signedproduct":
        assert terms == 256


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return choice[left][right]
    a = evaluate(left, choice)
    b = evaluate(right, choice)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def wrong_sign(expr):
    # Deliberately replace subtraction of a negative literal by subtraction
    # of its magnitude. Every case should detect this error.
    if type(expr) is int or expr[0] == "col":
        return expr
    op, left, right = expr
    if op == "-" and type(right) is int:
        right = abs(right)
    return op, wrong_sign(left), wrong_sign(right)


def main():
    fixtures = tuple(cases())
    assert len(fixtures) == 8 and fixtures == tuple(cases())
    for case in fixtures:
        validate(case)
    assert {label for label, _, _ in fixtures} == set(EXPECTED)
    for label, tables, expr in fixtures:
        result = sum(evaluate(expr, rows) for rows in product(*tables))
        assert result == EXPECTED[label], (label, result)
        broken = wrong_sign(expr)
        assert sum(evaluate(broken, rows) for rows in product(*tables)) != result, label
    print("Eight hand calculations matched and all eight sign errors were detected")


if __name__ == "__main__":
    main()
