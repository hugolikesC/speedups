"""Compare the specialist with the supplied unmodified comprehension."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


NAMES = ("fixtures", "shades", "finishes", "scenes")
LIMIT = 1_000_000


def read_application(path):
    spec = importlib.util.spec_from_file_location("lamp_application", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_result(data, expected):
    before = tuple(data.items())
    actual = solve(data)
    assert type(actual) is int
    assert actual == expected, (actual, expected)
    assert tuple(data.items()) == before


def random_catalogue(rng, trial):
    # Small shared domains exercise joins. Fresh integers also yield misses.
    shared = (-LIMIT, -2, -1, 0, 1, LIMIT, rng.randint(-LIMIT, LIMIT))
    keys = (rng.choice(shared),) if trial % 5 == 0 else shared

    def field():
        if rng.randrange(2):
            return rng.randint(-LIMIT, LIMIT)
        return rng.choice(shared)

    data = {}
    for i, name in enumerate(NAMES):
        rows = []
        length = rng.randint(1, 6)
        if trial % 17 == i:
            length = 0
        for _ in range(length):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif rng.randrange(6) == 0:
                rows.append((rng.choice(keys),) * 4)
            elif trial % 7 == 0:
                rows.append(tuple(field() for _ in range(4)))
            else:
                key = rng.choice(keys)
                second = rng.choice(keys) if i < 2 else field()
                rows.append((key, second, field(), field()))
        rng.shuffle(rows)
        data[name] = tuple(rows)
    return data


def check_dense():
    # Every complete selection has exactly one byte outside image storage.
    n = 8192
    m = LIMIT
    positive = (m, m, m, m)
    negative = (m, -m, m, m)
    data = {
        "fixtures": ((m, -m, m, 123),) * n,
        "shades": ((m, m, -m, -456),) * n,
        "finishes": ((-m, m, -m, 334),) * n,
        "scenes": (negative,) * n,
    }
    check_result(data, n**4 * (1 - 4 * m**3))
    data["scenes"] = (positive, negative) * (n // 2)
    check_result(data, n**4)
    data["shades"] = data["shades"][:1]
    check_result(data, n**3)


def main(path):
    app = read_application(path)
    for seed in (-8, 0, 1, 7, 23, 937):
        for n in (1, 2, 4, 9, 13, 16, 23):
            data = app.generate(seed, n)
            check_result(data, app.direct(data))

    rng = Random(91672)
    for trial in range(400):
        data = random_catalogue(rng, trial)
        check_result(data, app.direct(data))

    # Duplicate thresholds, one exact fit, a larger shade and missing keys.
    data = {
        "fixtures": ((1, 2, 0, -5), (1, 7, 6, 9), (2, 2, 3, 4)),
        "shades": ((1, -1, 7, -3), (1, 0, 4, 5), (9, -2, 7, 6)),
        "finishes": ((2, 2, -1, 0), (2, 4, 5, -10)),
        "scenes": ((-1, -1, 3, 4), (-2, 5, 5, 5), (-1, 7, 2, 2)),
    }
    check_result(data, app.direct(data))
    for shade in data["shades"]:
        single = dict(data, shades=(shade,))
        check_result(single, app.direct(single))
    check_result(dict.fromkeys(NAMES, ()), 0)
    check_dense()


if __name__ == "__main__":
    main(sys.argv[1])
