"""Use the original query on small inputs and a closed form on dense data."""

import importlib.util
from math import prod
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def compare(app, data):
    assert prod(map(len, data.values())) <= 8192
    original = data.copy()
    expected = app.direct(data)
    actual = solve(data)
    assert data == original
    assert type(actual) is int and actual == expected, (data, actual, expected)
    permuted = {key: tuple(reversed(rows)) for key, rows in data.items()}
    reverse = solve(permuted)
    assert type(reverse) is int and reverse == expected
    return actual


def varied(seed):
    rng = Random(seed)
    common = (-1_000_000, -1, 0, 1, 1_000_000)
    data = {}
    for name in ("windows", "batches", "checkers"):
        rows = []
        for _ in range(rng.randrange(1, 9)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif rng.randrange(6) == 0:
                rows.append((rng.choice(common),) * 4)
            else:
                rows.append(tuple(
                    rng.choice(common) if rng.randrange(3) else rng.randint(-1_000_000, 1_000_000)
                    for _ in range(4)
                ))
        rng.shuffle(rows)
        data[name] = tuple(rows)
    if seed % 11 == 0:
        data[rng.choice(tuple(data))] = ()
    return data


def hand_checks(app):
    tied = {
        "windows": ((3, -2, 2, 10), (0, 0, 9, 9), (3, -2, 2, 10)),
        "batches": ((1, 10, 2, 3),),
        "checkers": ((1, 1, 1, 1), (1, -2, 8, -7), (-2, 2, 3, 5)),
    }
    assert compare(app, tied) == -46
    tied["batches"] += ((1, 11, 2, 3),)
    assert compare(app, tied) == -46
    for name in tied:
        assert compare(app, {**tied, name: ()}) == 0
    tied["checkers"] = ((4, 6, -2, 1), (5, -6, 2, -1))
    assert compare(app, tied) == 0
    tied["checkers"] = ((1, 6, -2, 1),) * 4
    assert compare(app, tied) == 0


def dense():
    n = 8192
    m = 1_000_000
    data = {
        "windows": ((0, 0, 0, m), (0, 0, 0, -m)) * (n // 2),
        "batches": ((0, -m, m, m),) * n,
        "checkers": ((0, 0, 0, 0), (1, m, m, m)) * (n // 2),
    }
    # Both cutoffs qualify. Average slack cancels setup. Half the roster remains.
    result = solve(data)
    assert type(result) is int and result == -(n**3) * m**2


def main(path):
    spec = importlib.util.spec_from_file_location("delivery_workload", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (1, 2, 17, 91):
        for n in (1, 2, 5, 16, 27, 64):
            compare(app, app.generate(seed, n))
    for seed in range(320):
        compare(app, varied(seed))
    hand_checks(app)
    dense()
    print("Passed 24 application cases, 320 random cases, boundary and dense checks")


if __name__ == "__main__":
    main(sys.argv[1])
