"""Compare the menu specialization with full expression evaluation."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def direct(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    x = direct(a, rows)
    y = direct(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def compare(tables, expr):
    assert prod(map(len, tables)) <= 512
    expected = sum(direct(expr, rows) for rows in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, expr, actual, expected)
    return actual


def with_limits(template, prep, guests, finish):
    early = ("-", template[1][1][1], prep)
    late = ("*", guests, ("-", template[2][1][2][1], finish))
    return ("+", ("*", early, early), ("*", late, late))


def hand_checks(template):
    expr = with_limits(template, 2, 3, 4)
    dish = ((2, 3, 4, 5), (-2, 3, -4, 5))
    zero = ((0, 0, 0, 0),)
    assert compare((dish, zero, zero), expr) == 7568
    assert compare((dish, zero * 2, zero, dish), expr) == 30_272
    assert compare((dish, zero, zero, ()), expr) == 0
    assert compare((dish, zero, zero), with_limits(template, 2, 0, -5)) == 80
    assert compare((dish, zero, zero), with_limits(template, 2, -3, 4)) == 7568
    assert compare((dish[:1], zero, zero), with_limits(template, 6, 8, 20)) == 0

    # Equal column histograms can give unequal dish work through row pairing.
    paired = ((1, 2, 2, 5), (-1, -2, -2, -5))
    swapped = ((1, -2, 2, -5), (-1, 2, -2, 5))
    assert compare((paired, zero, zero), expr) == 648
    assert compare((swapped, zero, zero), expr) == 3560

    # Identical choices have the same cost. Avoid enumerating the large grid.
    limit = 1_000_000
    row = ((limit, -limit, -limit, -limit),)
    tables = (row * 127, row * 254, row * 63)
    expr = with_limits(template, limit, -limit, -limit)
    gap = 3 * limit**2 + limit
    expected = 127 * 254 * 63 * (1 + limit**2) * gap**2
    assert solve(tables, expr) == expected


def varied(seed):
    rng = Random(seed)
    tables = []
    for size in rng.sample(range(1, 6), 3):
        rows = []
        for _ in range(size):
            x = rng.randint(-1_000_000, 1_000_000)
            if seed % 3 == 0:
                row = (x, -x, x, x)
            elif seed % 3 == 1:
                row = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4))
            else:
                row = tuple(rng.randint(-3, 3) for _ in range(4))
            rows.append(row)
        if seed % 4 == 0:
            rows[-1] = rows[0]
        rng.shuffle(rows)
        tables.append(tuple(rows))
    if seed % 7 == 0:
        tables.append(((1, 2, 3, 4), (-1, -2, -3, -4)))
    if seed % 11 == 0:
        tables[seed % 3] = ()
    return tuple(tables)


def main():
    spec = spec_from_file_location("application", sys.argv[1])
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    templates = []
    for seed in range(12):
        for n in (1, 3, 8):
            tables, expr = application.generate(seed, n)
            compare(tables, expr)
        templates.append(expr)
    hand_checks(templates[0])
    for seed in range(240):
        expr = templates[seed % len(templates)]
        if seed % 5 == 0:
            rng = Random(seed + 1000)
            expr = with_limits(expr, *(rng.randint(-1_000_000, 1_000_000) for _ in range(3)))
        compare(varied(seed), expr)
    print("Hand checks, 36 application cases and 240 random trials passed")


if __name__ == "__main__":
    main()
