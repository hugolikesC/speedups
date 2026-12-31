"""Differential tests and two closed forms for dense catalogues."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


LIMIT = 1_000_000
NAMES = ("panels", "rolls", "glues", "tapes")


def load_workload(filename):
    spec = importlib.util.spec_from_file_location("rug_workload", filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(data, expected):
    before = tuple(data.items())
    result = solve(data)
    assert type(result) is int and result == expected, (result, expected)
    assert tuple(data.items()) == before
    assert all(data[key] is table for key, table in before)


def compare(app, data):
    size = 1
    for table in data.values():
        size *= max(1, len(table))
        assert all(len(row) == 4 and all(type(v) is int and abs(v) <= LIMIT for v in row)
                   for row in table)
    assert size <= 4096
    expected = app.direct(data)
    verify(data, expected)
    verify({name: table[::-1] for name, table in reversed(tuple(data.items()))}, expected)


def random_input(seed):
    rng = Random(seed)
    shared = (-LIMIT, -17, -3, -1, 0, 1, 4, 14, LIMIT)

    def integer():
        if rng.randrange(4):
            return rng.choice(shared)
        return rng.randint(-LIMIT, LIMIT)

    rows = {}
    for name in NAMES:
        table = []
        for _ in range(rng.randint(1, 5)):
            if rng.randrange(5) == 0:
                table.append([integer()] * 4)
            else:
                table.append([integer() for _ in range(4)])
        rows[name] = table

    if seed % 4:
        # Leave the other rows arbitrary, including possible unmatched keys.
        panel, roll, glue, tape = (rows[name][0] for name in NAMES)
        roll[0] = panel[0] if seed % 2 else max(roll[0], panel[0])
        glue[1] = roll[2]
        tape[0] = panel[2]
    if seed % 5 == 0:
        for table in rows.values():
            table.append(table[0][:])
    if seed % 13 == 0:
        rows[NAMES[(seed // 13) % 4]] = []
    for table in rows.values():
        rng.shuffle(table)
    return {name: tuple(map(tuple, table)) for name, table in rows.items()}


def endpoints(app):
    # Several cuts share a successor roll. The widest raw roll has no glue.
    data = {
        "panels": tuple((w, 3 - w // 2, 4, -w)
                        for w in (LIMIT, -9, 0, 1, 8, -4, -9, -LIMIT, 6, 9, 5)),
        "rolls": ((-4, -2, 8, 0), (8, 13, 8, 0), (LIMIT, 0, 99, 0),
                  (8, 4, 7, 0), (-4, -2, 8, 0)),
        "glues": ((0, 8, -5, 6), (0, 8, 6, -5), (0, 7, 11, 0)),
        "tapes": ((4, -3, 7, 0), (4, 2, -7, 0), (5, 0, 1, 1)),
    }
    compare(app, data)
    compare(app, dict(data, glues=((1, 3, 2, 4),)))
    compare(app, dict(data, tapes=((3, 0, 5, 0),)))
    compare(app, dict(data, panels=((9, -1, 4, LIMIT),)))


def closed_forms():
    # All 2**52 selections match exactly at the signed input limit.
    n, m = 8192, LIMIT
    data = {
        "panels": ((m, -m, -m, -m),) * n,
        "rolls": ((m, m, -m, 0),) * n,
        "glues": ((0, -m, m, -m),) * n,
        "tapes": ((-m, m, m, 0),) * n,
    }
    expected = n**4 * (-3 * m**3 + m**2 - 1000 * m)
    assert abs(expected) > 2**64
    verify(data, expected)

    # Roll 2j accepts the first j odd widths. Their sum is j squared.
    n = 2048
    data = {
        "panels": tuple((2 * i - 1, 1, 0, 0) for i in range(1, n + 1)),
        "rolls": tuple((2 * j, 1, 7, 0) for j in range(n, 0, -1)),
        "glues": ((0, 7, 3, 2),) * 3,
        "tapes": ((0, 0, 0, 0),) * 2,
    }
    squares = n * (n + 1) * (2 * n + 1) // 6
    verify(data, 2 * 3 * 2 * squares)


if __name__ == "__main__":
    app = load_workload(sys.argv[1])
    for seed in (0, 1, 2, 18, 97, -403):
        for n in (1, 2, 5, 9, 12, 16):
            compare(app, app.generate(seed, n))
    for seed in range(512):
        compare(app, random_input(seed))
    endpoints(app)
    closed_forms()
    print("Passed 36 generated, 512 random and 4 boundary inputs plus 2 closed forms.")
