"""Check all tiny assemblies using independent centre and width arithmetic."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr, table_count):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < table_count
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    size_a, depth_a, terms_a = shape(a, table_count)
    size_b, depth_b, terms_b = shape(b, table_count)
    terms = terms_a * terms_b if op == "*" else terms_a + terms_b
    return 1 + size_a + size_b, 1 + max(depth_a, depth_b), terms


def interpret(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = interpret(a, rows), interpret(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def geometric_score(rotor, pads, mount):
    # Twice the sum of two squares is the square of the sum plus
    # the square of the difference. This avoids measuring either gap.
    twice_score = 0
    for i in (0, 2):
        offset = mount[i] + mount[i + 1]
        centre = rotor[i] + rotor[i + 1] - pads[i] - pads[i + 1] - 2 * offset
        width = (rotor[i + 1] - rotor[i]) - (pads[i + 1] - pads[i])
        twice_score += centre ** 2 + width ** 2
    assert twice_score % 2 == 0
    return twice_score // 2


def check(seed, n):
    result = generate(seed, n)
    assert result == generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 127 and depth <= 32 and terms <= 64
    for a, b, c, d in tables[2]:
        assert abs(a + b + c + d) <= 12
    if n <= 6:
        actual = expected = 0
        for rows in product(*tables):
            measured = interpret(expr, rows)
            geometric = geometric_score(*rows)
            assert type(measured) is int and measured == geometric >= 0
            actual += measured
            expected += geometric
        assert actual == expected


def main():
    _, expr = generate(1, 1)
    sample = ((4, 10, -2, 2), (1, 0, 0, 3), (3, -2, 1, 1))
    assert interpret(expr, sample) == geometric_score(*sample) == 110
    same = (5, -6, 1, 3)
    assert interpret(expr, (same, same, (10, -10, -6, 6))) == 0
    for seed in (0, 1, 31, 809):
        for n in (1, 2, 4, 6):
            check(seed, n)
    check(29, 8192)
    assert generate(31, 4)[0] != generate(809, 4)[0]
    for invalid in (-1, 0, 8193, True):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid lot size accepted")
    print("OK")


if __name__ == "__main__":
    main()
