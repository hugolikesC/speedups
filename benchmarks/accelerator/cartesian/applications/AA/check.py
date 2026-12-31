"""Check the formula grammar, physical fit and a separate spatial partition."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        assert type(x) is type(y) is int and 0 <= x < 4 and 0 <= y < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    nx, dx, tx = shape(x)
    ny, dy, ty = shape(y)
    terms = tx * ty if op == "*" else tx + ty
    return 1 + nx + ny, 1 + max(dx, dy), terms


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return rows[x][y]
    a, b = evaluate(x, rows), evaluate(y, rows)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def gaps(top, legs, hardware, pads):
    # Partition the carton into horizontal sheets, a rim, four lanes
    # and the remaining strip beside the legs.
    length, width, core, skin = top
    shaft, side, plate, gauge = legs
    a, b, c, boxes = hardware
    end, edge, face, divider = pads
    area = (length + 2 * end) * (width + 2 * edge)
    sheets = area * (2 * face + divider)
    rim = (area - length * width) * (core + 2 * skin + plate)
    lane = shaft * (plate**2 - side**2) + (length - shaft - gauge) * plate**2
    strip = length * (width - 4 * plate) * plate - boxes * a * b * c
    assert min(sheets, rim, lane, strip) >= 0
    return sheets + rim + 4 * lane + strip


def check(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 2 and job == generate(seed, n)
    tables, expr = job
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, n, (n + 1) // 2, (n + 3) // 4)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and 0 < x <= 1_000_000 for x in row)
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 25

    # These extrema suffice for all combinations, including the largest job.
    tops, legs, kits, _ = tables
    shortest = min(t[0] for t in tops)
    narrowest = min(t[1] for t in tops)
    assert all(side <= plate and shaft + gauge <= shortest
               for shaft, side, plate, gauge in legs)
    assert 4 * max(l[2] for l in legs) + max(k[1] for k in kits) <= narrowest
    assert max(k[0] * k[3] for k in kits) <= shortest
    assert max(k[2] for k in kits) <= min(l[2] for l in legs)

    if n <= 7:
        for rows in product(*tables):
            assert evaluate(expr, rows) == gaps(*rows)
    return expr


def main():
    for seed in (1, 12, 307):
        for n in (1, 3, 7):
            check(seed, n)
    expr = check(19, 8192)
    sample = ((1000, 600, 18, 1), (700, 50, 80, 4),
              (200, 100, 40, 1), (20, 10, 5, 3))
    assert evaluate(expr, sample) == gaps(*sample) == 52_960_000
    assert generate(3, 7)[0] != generate(4, 7)[0]
    for invalid in (0, 8193, False):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")
    print("All packing, formula and generation checks passed.")


if __name__ == "__main__":
    main()
