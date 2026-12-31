"""Check the exact nested sum and an independent model using chapter boundaries."""

import sys
from itertools import combinations
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _paper, direct, generate


def dimensions(expr, used):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < 3
        used.add(expr[1])
        return 1, 1, 1
    op, a, b = expr
    assert op in ("+", "-", "*")
    na, da, pa = dimensions(a, used)
    nb, db, pb = dimensions(b, used)
    return na + nb + 1, max(da, db) + 1, pa + pb if op == "*" else max(pa, pb)


def validate(seed, n):
    job = generate(seed, n)
    assert type(job) is tuple and len(job) == 2 and job == generate(seed, n)
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (0, 1), (1, 0, 1))
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(v) is int for v in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
    used = set()
    size, depth, degree = dimensions(expr, used)
    assert size <= 63 and depth <= 24 and degree == 1 and used == {0, 1, 2}
    assert expr == generate(seed, 0)[1]
    return job


def general(bounds, expr):
    def value(node, pos):
        if type(node) is int:
            return node
        if node[0] == "var":
            return pos[node[1]]
        op, left, right = node
        x, y = value(left, pos), value(right, pos)
        if op == "+":
            return x + y
        if op == "-":
            return x - y
        return x * y

    def walk(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        limit = row[0] + sum(c * p for c, p in zip(row[1:], prefix))
        return sum(walk(prefix + (x,)) for x in range(limit))

    return walk(())


def boundary_orders(n, teams, participants, sheets):
    # Pick the gaps before, between and after the two volumes.
    result = 0
    for begin, middle, end in combinations(range(n + 1), 3):
        result += teams + participants
        for chapter in range(begin, end):
            copies = teams if chapter < middle else participants
            result += copies * sheets
    return result


def check():
    # Three chapters with three shared and nine personal copies. Two
    # two-chapter orders take 36 each. The longer splits take 54 and 42.
    example = ((3,), (0, 1), (1, 0, 1)), _paper(3, 9, 2)
    assert direct(*example) == general(*example) == 2 * 36 + 54 + 42 == 168
    settings = set()
    for seed in (*range(21), -541, 2**79 + 33):
        rng = Random(seed)
        teams = 3 + rng.getrandbits(3)
        people = teams * (2 + rng.getrandbits(2))
        sheets = 2 + rng.getrandbits(2)
        settings.add((teams, people, sheets))
        for n in range(9):
            job = validate(seed, n)
            total = direct(*job)
            assert type(total) is int
            assert total == general(*job) == boundary_orders(n, teams, people, sheets)
    assert len(settings) >= 10
    validate(72, 10**12)


if __name__ == "__main__":
    check()
