"""Evaluate the supplied expression literally on tiny Cartesian products."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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


def compare(tables, expr):
    assert prod(max(1, len(t)) for t in tables) <= 4096
    expected = sum(evaluate(expr, rows) for rows in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (tables, actual, expected)
    return actual


def hand_checks(expr):
    departures = ((5, 2, 7, 11), (1, 4, -5, -2))
    mixes = ((2, -1, 0, 0), (0, 1, 0, 0))
    cards = ((3, 4, 0, 0),)
    # Opposite seat counts cancel gross receipts but leave rider costs.
    assert compare((departures, mixes, cards), expr) == -9000
    assert compare((departures[:1], mixes[:1], cards), expr) == -3194
    assert compare((departures, mixes, cards, cards * 3), expr) == -27000
    opposite = cards + ((-3, -4, 0, 0),)
    assert compare((departures[:1], mixes * 2, opposite), expr) == -25600
    for i in range(4):
        tables = (departures, mixes, cards, cards)
        assert compare(tables[:i] + ((),) + tables[i + 1:], expr) == 0

    # A closed form checks large multiplicities without enumerating them.
    limit = 1_000_000
    entry = (limit, -limit, limit, -limit)
    n = 1024
    large = ((entry,) * n,) * 3
    per_choice = 2 * limit * (4 * limit**2 - 100 * limit) + 100 * limit
    assert solve(large, expr) == per_choice * n**3
    try:
        solve((departures, mixes, cards), ("col", 0, 0))
    except ValueError:
        pass
    else:
        raise AssertionError("unrecognized expression was accepted")


def random_tables(seed):
    rng = Random(seed)
    levels = (-1_000_000, -7, -1, 0, 1, 5, 1_000_000)
    count = 3 + seed % 3

    def make_row():
        if seed % 2:
            return tuple(rng.choice(levels) for _ in range(4))
        return tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(4))

    tables = []
    for i in range(count):
        length = rng.randint(1, 4)
        rows = [make_row() for _ in range(length)]
        if length > 1 and rng.randrange(2):
            rows[-1] = rows[0]
        rng.shuffle(rows)
        if seed % 13 == 0 and i == (seed // 13) % count:
            rows.clear()
        tables.append(tuple(rows))
    return tuple(tables)


def main(path):
    spec = spec_from_file_location("tour_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (0, 1, 2, 11, 404):
        for n in (1, 2, 4, 5, 16, 17, 31, 37):
            tables, expr = workload.generate(seed, n)
            compare(tables, expr)
    hand_checks(expr)
    for seed in range(480):
        compare(random_tables(seed), expr)
    print("40 generated batches, 480 random trials and hand checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
