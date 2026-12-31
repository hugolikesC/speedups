"""Compare the postcard specialist with direct evaluation on tiny products."""

import os
import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def evaluate(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    left, right = evaluate(a, rows), evaluate(b, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def compare(tables, expr, known=None):
    assert prod(map(len, tables)) <= 2500
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    if known is not None:
        assert expected == known, (expected, known)
    for sample in (tables, tuple(table[::-1] for table in tables)):
        actual = solve(sample, expr)
        assert type(actual) is int and actual == expected, (sample, expected, actual)


def targeted(expr):
    order = ((1, 0, 0, 0),)
    plate_only = ((0, 0, 1, 0),)
    layout = ((1, 1, 1, 0),)
    stock = ((1, 0, 0, 0),)
    for mask in range(1, 8):
        tables = tuple(
            () if mask & (1 << i) else table
            for i, table in enumerate((order, layout, stock))
        )
        compare(tables, expr, 0)

    # Paired changes preserve every column sum but change the answer.
    for copies in (1, 2):
        for p, q, mass in ((2, 4, 118), (4, 2, 90)):
            layouts = ((2, 3, p, 1), (4, 5, q, 1))
            compare((order, layouts, stock * copies), expr, copies * mass)
        for a, b, mass in ((1, 3, 110), (3, 1, 42)):
            stocks = ((a, 0, 0, 2), (b, 0, 1, 4))
            compare((plate_only, layout * copies, stocks), expr, copies * mass)

    # Signed orders cancel except for the fixed setup per job.
    orders = ((1, 0, 1, 0), (-1, 0, -1, 0))
    compare((orders, ((2, 3, 99, 5),), ((7, 0, 0, 1),)), expr, 420)
    # Only the quadratic trim term survives.
    stocks = ((1, 0, -1, 0), (-2, 0, 0, 0), (1, 0, 1, 0))
    compare((order, layout * 2, stocks), expr, 16)
    m = 1_000_000
    row = ((m, m, m, m),)
    compare((row * 2, row * 3, row * 4), expr, 24 * (4 * m**2 + m) * 18 * m**3)


def random_field(rng):
    bound = rng.choice((8, 1_000_000))
    return rng.choice((-bound, 0, bound, rng.randint(-bound, bound)))


def random_table(rng, length):
    rows = []
    for _ in range(length):
        if rows and rng.randrange(4) == 0:
            rows.append(rng.choice(rows))
        else:
            rows.append(tuple(random_field(rng) for _ in range(4)))
    return tuple(rows)


def main(path):
    spec = spec_from_file_location("postcard_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    _, expr = workload.generate(1, 1)
    for seed in (0, 1, 2, 71):
        for n in (1, 5, 7, 13, 25, 50):
            tables, formula = workload.generate(seed, n)
            assert formula == expr
            compare(tables, formula)

    targeted(expr)
    rng = Random(24017)
    for trial in range(512):
        lengths = [rng.randint(2, 5) for _ in range(3)]
        if trial % 4 != 3:
            lengths[trial % 4] = 0 if trial % 5 == 0 else 1
        compare(tuple(random_table(rng, n) for n in lengths), expr)
    print("Passed 24 generated, 18 targeted and 512 random cases in both row orders.")


if __name__ == "__main__":
    main(sys.argv[1])
