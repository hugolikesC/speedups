"""Check the specialist against direct interpretation of the supplied expression."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, left, right = node
    if op == "col":
        return rows[left][right]
    x = evaluate(left, rows)
    y = evaluate(right, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def compare(tables, expr, known=None):
    assert prod(map(len, tables)) <= 512
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    if known is not None:
        assert expected == known
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (tables, result, expected)


def examples(expr):
    tile = (3, 5, 1, 1)
    profile = (5, 2, 7, 3)
    blend = (4, 6, 2, -3)
    basic = ((tile,), (profile,), (blend,))
    compare(basic, expr, 96)
    for k in range(3):
        compare(basic[:k] + ((),) + basic[k + 1:], expr, 0)
    compare(((tile,) * 2, (profile,) * 3, (blend,) * 4), expr, 96 * 24)
    compare(((tile, (3, 5, 1, 5)), (profile,), (blend,)), expr, 0)
    # Each blend column sums to zero, but the paired products do not.
    correlated = ((1, 1, 1, -1), (-1, -1, -1, 1))
    compare(((tile,), (profile,), correlated), expr, -4)
    compare(((tile,), ((0, 0, 7, 3),), (blend,)), expr, -48)
    compare(((tile,), ((5, 2, 3, 3),), (blend,)), expr, 144)
    compare(((tile,), ((3, 2, 7, 3),), (blend,)), expr, 0)
    compare(((tile,), (profile, (2, 5, 3, 7)), (blend,)), expr, 0)
    compare(((tile,), ((1, 0, 0, 1),), (blend,)), expr, 60)

    # A hand calculation suffices for these repeated extreme rows.
    m = 1_000_000
    large = (((m, m, -m, 0),) * 257, ((m, -m, 0, 0),) * 65, ((m, m, 0, 0),) * 33)
    result = solve(large, expr)
    assert type(result) is int and result == 18 * m**5 * 257 * 65 * 33


def random_tables(seed):
    rng = Random(seed)
    lengths = rng.sample((1, 2, 3, 4, 5), 3)
    if seed % 13 == 0:
        lengths[seed % 3] = 0
    tables = []
    for count in lengths:
        rows = []
        for _ in range(count):
            if seed % 4 == 0:
                row = tuple(rng.choice((-1_000_000, -1, 0, 1, 1_000_000)) for _ in range(4))
            elif seed % 4 == 1:
                a, b = rng.randint(-50, 50), rng.randint(-50, 50)
                row = (a, -a, b, a + b)
            else:
                row = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4))
            rows.append(row)
        if count > 1 and seed % 3 == 0:
            rows[-1] = rows[0]
        rng.shuffle(rows)
        tables.append(tuple(rows))
    return tuple(tables)


def main(path):
    spec = spec_from_file_location("glaze_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    _, expr = workload.generate(1, 1)
    for seed in (0, 1, 2, 5, 23):
        for n in (1, 3, 5, 9, 17):
            tables, supplied = workload.generate(seed, n)
            assert supplied == expr
            compare(tables, supplied)
    examples(expr)
    for seed in range(256):
        compare(random_tables(seed), expr)


if __name__ == "__main__":
    main(sys.argv[1])
