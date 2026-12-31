"""Compare the screen-printing specialist with the supplied expression."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(expr, rows):
    """Interpret the input tree on one physical selection of rows."""
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    left, right = evaluate(x, rows), evaluate(y, rows)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    raise AssertionError(op)


def check(tables, expr, known=None):
    assert prod(map(len, tables)) <= 4096
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    if known is not None:
        assert expected == known, (expected, known)
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, actual, expected)
    return actual


def edge_cases(expr):
    quote = (
        ((10, 2, 3, 450),),
        ((70, 5, 10, 200),),
        ((1200, 4, 10, 30),),
        ((6, 4, 2, 5),),
    )
    check(quote, expr, 2_611_200)

    supplier = ((0, 0, 0, 0),)
    ink = ((2, 3, 7, 100),)
    crew = ((4, 1, 2, 5),)
    # Cancel the screen count, then the pass count, then both.
    check((((2, 1, 4, 0), (1, 0, -4, 0)), supplier, ink, crew), expr, -80_048)
    check((((1, -1, 3, 0),), supplier, ink, crew), expr, -375_042)
    orders = ((2, 1, 5, 10), (2, 1, -5, 10))
    tables = (orders, supplier * 2, ink * 3, crew * 4)
    check(tables, expr, 960_000)
    for i in range(4):
        check(tables[:i] + ((),) + tables[i + 1:], expr, 0)

    # Same column sums, different pairing of ink price and grams.
    order = ((1, 0, 1, 0),)
    quotes = ((2, 3, 0, 0), (5, 7, 0, 0))
    swapped = ((2, 7, 0, 0), (5, 3, 0, 0))
    free_crew = ((0, 0, 0, 0),)
    check((order, supplier, quotes, free_crew), expr, -41)
    check((order, supplier, swapped, free_crew), expr, -29)

    # Every combination is identical, so one interpretation suffices.
    high = (1_000_000,) * 4
    lengths = (103, 107, 109, 113)
    expected = evaluate(expr, (high,) * 4) * prod(lengths)
    result = solve(tuple((high,) * n for n in lengths), expr)
    assert type(result) is int and result == expected and abs(result) > 2**63


def random_cases(expr):
    rng = Random(31017)
    extremes = (-1_000_000, -2, -1, 0, 1, 2, 1_000_000)
    for trial in range(240):
        lengths = [1, 2, 3, 4]
        rng.shuffle(lengths)
        if trial % 12 == 0:
            lengths[(trial // 12) % 4] = 0
        tables = []
        for n in lengths:
            rows = []
            for i in range(n):
                if i and (trial % 3 == 0 or rng.randrange(5) == 0):
                    rows.append(rng.choice(rows))
                else:
                    rows.append(tuple(rng.choice(extremes) if rng.randrange(2)
                                      else rng.randint(-1_000_000, 1_000_000)
                                      for _ in range(4)))
            tables.append(tuple(rows))
        expected = check(tuple(tables), expr)
        if trial % 5 == 1:
            check(tuple(t[::-1] for t in tables), expr, expected)


def main(path):
    spec = spec_from_file_location("bw_workload", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    _, expr = app.generate(0, 1)
    for seed in (1, 2, 17, 271):
        for size in (1, 4, 7, 9, 13):
            tables, formula = app.generate(seed, size)
            assert formula == expr
            check(tables, formula)
    edge_cases(expr)
    random_cases(expr)
    print("Passed 20 application cases, 240 random trials, reversals and edge cases.")


if __name__ == "__main__":
    main(sys.argv[1])
