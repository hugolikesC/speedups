"""Check the input contract and count matrix operations independently."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str and op in ("col", "+", "-", "*")
    if op == "col":
        assert type(a) is type(b) is int and 0 <= a < 4 and 0 <= b < 4
        return 1, 1, 1
    na, da, ta = shape(a)
    nb, db, tb = shape(b)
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
    return x * y


def multiply(left, right):
    assert left[1] == right[0]
    output = (left[0], right[1])
    cells = output[0] * output[1]
    products = cells * left[1]
    additions = products - cells
    return output, products + additions


def direct(rows):
    (frames, _, batches, tile), *axes = rows

    def round_up(length):
        return ((length + tile - 1) // tile) * tile

    # Rebuild the dimensions from nominal counts without reading padding.
    m = round_up(frames)
    k, h, p = (round_up(width - omitted) for _, _, width, omitted in axes)
    x, a, b = (m, k), (k, h), (h, p)
    xa, first = multiply(x, a)
    left, second = multiply(xa, b)
    ab, setup = multiply(a, b)
    right, apply = multiply(x, ab)
    assert left == right == (m, p)
    return sum(first + second - apply for _ in range(batches)) - setup


def check(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 4
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 48
    tile = tables[0][0][3]
    assert tile in (8, 16, 32)
    for i, table in enumerate(tables):
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            active, pad, a, b = row
            assert active > 0 and 0 <= pad < tile and (active + pad) % tile == 0
            if i == 0:
                assert a >= 1 and b == tile
            else:
                assert active == a - b and 0 <= b <= a // 8
    if n <= 4:
        for rows in product(*tables):
            assert evaluate(expr, rows) == direct(rows)
    return expr


if __name__ == "__main__":
    for seed in (1, 2, 7, 31):
        for size in (1, 2, 4):
            check(seed, size)
    expr = check(11, 8192)
    wide = ((61, 3, 8, 8), (15, 1, 16, 1), (60, 4, 64, 4), (7, 1, 8, 1))
    narrow = ((5, 3, 1, 8), (64, 0, 64, 0), (8, 0, 8, 0), (64, 0, 64, 0))
    assert evaluate(expr, wide) == direct(wide) > 0
    assert evaluate(expr, narrow) == direct(narrow) < 0
    print("Matrix shapes, arithmetic, both signs and maximum generation passed")
