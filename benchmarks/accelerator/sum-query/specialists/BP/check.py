"""Test the lighting sweep against the original comprehension on tiny inputs."""

import importlib.util
import os
import sys
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


LIMIT = 1_000_000


def compare(direct, data):
    expected = direct(data)
    actual = solve(data)
    assert type(actual) is int and actual == expected, (data, expected, actual)
    reversed_data = {name: rows[::-1] for name, rows in data.items()}
    assert solve(reversed_data) == expected
    return actual


def random_tables(seed):
    rng = Random(seed)
    domain = rng.choice(((-LIMIT, -1, 0, 1, LIMIT), (-2, 0, 0, 2), (0,), None))
    empty = rng.randrange(3) if seed % 9 == 0 else -1
    tables = {}
    for i, name in enumerate(("rooms", "panels", "bids")):
        rows = []
        for _ in range(0 if i == empty else rng.randint(1, 7)):
            if rows and rng.randrange(4) == 0:
                row = rng.choice(rows)
            elif rng.randrange(6) == 0:
                row = (rng.choice((-LIMIT, -3, 0, 9, LIMIT)),) * 4
            else:
                row = tuple(rng.randint(-LIMIT, LIMIT) if domain is None or rng.randrange(5) == 0
                            else rng.choice(domain) for _ in range(4))
            rows.append(row)
        if rows and seed % 2 == 0:
            row = list(rows[0])
            if name == "rooms":
                row[1] = -LIMIT
            elif name == "panels":
                row[0], row[3] = LIMIT, -19
            else:
                row[0] = -19
            rows[0] = tuple(row)
        rng.shuffle(rows)
        tables[name] = tuple(rows)
    return tables


def boundaries(direct):
    # The two visit fees cancel. Products of minutes and rates do not.
    data = {"rooms": ((1, 4, 0, 0),),
            "panels": ((4, 0, 123, 8), (5, 0, 0, 8), (6, 1, 2, -8)),
            "bids": ((8, 3, -1, -2), (8, -3, 1, 2))}
    assert compare(direct, data) == -4000
    for name in data:
        assert compare(direct, {**data, name: ()}) == 0
    assert compare(direct, {**data, "rooms": ((2, 5, 0, 0),)}) == 0
    assert compare(direct, {**data, "bids": ((17, 1, 1, 1),)}) == 0

    # Opposite fixture counts leave a nonzero sum of fixture-hours.
    paired = {"rooms": ((2, 0, 3, 0), (-2, 0, -3, 0)),
              "panels": ((1, 5, 0, 0),), "bids": ((0, 0, 0, 0),)}
    assert compare(direct, paired) == -23 * 60


def large():
    # Only the first half of each table can match. There are 4096**3
    # accepted triples, each with zero net visit budget and signed power.
    k, m = 4096, LIMIT
    data = {"rooms": ((m, 0, m, 1000),) * k + ((1, 1, 1, 2),) * k,
            "panels": ((1, -m, 0, -7),) * k + ((0, 3, 4, -7),) * k,
            "bids": ((-7, 1000, m, m),) * k + ((7, 0, 0, 0),) * k}
    total = solve(data)
    assert type(total) is int and total == -(1000 - 23) * m**3 * k**3


def check(path):
    spec = importlib.util.spec_from_file_location("lighting_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (1, 2, 17, 101):
        for n in (1, 2, 5, 11, 16, 31):
            compare(app.direct, app.generate(seed, n))
    for seed in range(384):
        compare(app.direct, random_tables(seed))
    boundaries(app.direct)
    large()
    print("Passed 24 application inputs, 384 random trials, boundaries and dense case.")


if __name__ == "__main__":
    check(sys.argv[1])
