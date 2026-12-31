"""Validate the expression and compare it with a physical mass balance."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr, table_count):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < table_count
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, table_count)
    nb, db, tb = shape(b, table_count)
    return 1 + na + nb, 1 + max(da, db), ta * tb if op == "*" else ta + tb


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
    assert op == "*"
    return x * y


def mass_balance(tile, coats, blend):
    w, h, margin, label = tile
    frame = 2 * margin * w + 2 * margin * (h - 2 * margin)
    area = w * h - frame - label
    applied = lost = 0
    for i in (0, 2):
        applied += area * coats[i] * blend[i] * blend[i + 1]
        lost += area * coats[i + 1] * blend[i] * blend[i + 1]
    return applied - lost


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 3
    assert tuple(map(len, tables)) == (n, (n + 3) // 4, (n + 7) // 8)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 65_536
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
    nodes, depth, terms = shape(expr, len(tables))
    assert nodes <= 127 and depth <= 32 and terms == 20
    tiles, coats, blends = tables
    for w, h, border, label in tiles:
        assert 0 <= 2 * border < min(w, h)
        assert 0 <= label < (w - 2 * border) * (h - 2 * border)
    for base, loss, top, runoff in coats:
        assert 0 <= loss < base and 0 <= runoff <= top
        assert 220 <= base + top <= 640
    for load, blue, upper, upper_blue in blends:
        assert 0 <= upper <= load and 0 <= blue <= 1000 and 0 <= upper_blue <= 1000
    if n <= 17:
        for rows in product(*tables):
            assert evaluate(expr, rows) == mass_balance(*rows)
    return expr


def main():
    _, expr = generate(3, 1)
    for seed in (3, 47, 612):
        for n in (1, 4, 9, 17, 8192):
            generated = check(seed, n)
            assert generated == expr
    # One nanolitre at one milligram per millilitre and one part per thousand.
    unit = ((1, 1, 0, 0), (1, 0, 0, 0), (1, 1, 0, 0))
    assert evaluate(expr, unit) == 1
    two_coats = ((10, 10, 1, 4), (200, 20, 100, 10), (50, 250, 20, 500))
    assert evaluate(expr, two_coats) == 189_000_000
    for invalid in (-1, 0, 8193, True):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("Glaze checks passed")


if __name__ == "__main__":
    main()
