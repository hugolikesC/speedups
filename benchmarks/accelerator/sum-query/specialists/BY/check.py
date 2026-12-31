"""Compare the warehouse specialist with the supplied direct query."""

import importlib.util
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


LIMIT = 1_000_000
NAMES = ("waves", "routes", "carts", "pickers")


def check(data, expected):
    before = data.copy()
    actual = solve(data)
    assert type(actual) is int and actual == expected, (actual, expected)
    assert data == before


def small_input(seed):
    rng = random.Random(seed)
    common = (-LIMIT, -2, -1, 0, 1, 2, LIMIT)

    def field():
        if rng.randrange(4):
            return rng.choice(common)
        return rng.randint(-LIMIT, LIMIT)

    tables = {}
    for name in NAMES:
        rows = []
        for _ in range(rng.randrange(6)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif rng.randrange(5) == 0:
                rows.append((field(),) * 4)
            else:
                rows.append((field(), field(), field(), field()))
        tables[name] = rows

    # Include arbitrary matching shifts, exact capacities and strict lock ties.
    if seed % 3:
        ready = rng.randint(-LIMIT, LIMIT - 1)
        size, shift = field(), field()
        tables["waves"].append((ready, size, field(), field()))
        tables["routes"].append((ready, field(), field(), shift))
        tables["routes"].append((ready + 1, field(), field(), shift))
        tables["carts"].append((size, field(), field(), field()))
        tables["pickers"].append((shift, field(), field(), field()))
    for rows in tables.values():
        rng.shuffle(rows)
    return {name: tuple(rows) for name, rows in tables.items()}


def large_cases():
    n = 8192
    m = LIMIT
    dense = {
        "waves": ((-m, m, m, m),) * n,
        "routes": ((m, m, m, -m),) * n,
        "carts": ((m, m, m, m),) * n,
        "pickers": ((-m, m, m, m),) * n,
    }
    check(dense, n**4 * (10 * m + m * (4 * m * m + m)))

    # At release i, each of (n-i)(n-i-1) cart and route pairs pays one fee.
    stepped = {
        "waves": tuple((i, i, 0, 0) for i in reversed(range(n))),
        "routes": tuple((i, 0, 0, 7) for i in range(n)),
        "carts": tuple((i, 0, 0, 1) for i in reversed(range(n))),
        "pickers": ((7, 0, 0, 0),),
    }
    check(stepped, 10 * (n - 1) * n * (n + 1) // 3)


def main():
    spec = importlib.util.spec_from_file_location("warehouse_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)

    boundary = {
        "waves": ((15, 2, 3, 5),),
        "routes": ((15, 9, 0, 1), (30, 9, 10, 1)),
        "carts": ((1, 6, 4, 1), (2, 6, 4, 50)),
        "pickers": ((1, 9, 10, 2), (0, 7, 3, 2)),
    }
    cancellation = {
        "waves": ((0, 0, 1, 0),),
        "routes": ((1, 0, 0, 1),),
        "carts": ((0, 0, 0, 5),),
        "pickers": ((1, 2, 3, 0), (1, -2, -3, 0)),
    }
    for data, expected in ((boundary, 1508), (cancellation, 112)):
        assert workload.direct(data) == expected
        check(data, expected)
    for name in NAMES:
        data = {**boundary, name: ()}
        check(data, workload.direct(data))

    # Different line and unit counts share eligibility. Distinct shifts -1
    # and -2 must stay separate even when their integer hashes collide.
    mixed = {
        "waves": ((-2, 0, 3, 7), (-2, 1, -5, 2), (-2, 0, 4, 0), (0, 1, 1, 1)),
        "routes": ((-1, 2, 4, -1), (0, 3, 1, -2), (1, 1, 5, -1)),
        "carts": ((1, 7, 8, -3), (0, -1, 3, 5), (1, 7, 8, -3)),
        "pickers": ((-1, 4, -8, 2), (-2, 2, 3, 1), (-1, -4, 7, 1)),
    }
    check(mixed, workload.direct(mixed))

    for seed in (1, 2, 7, 19, 83):
        for n in (1, 2, 4, 8, 16, 20):
            data = workload.generate(seed, n)
            check(data, workload.direct(data))
    for seed in range(420):
        data = small_input(seed)
        check(data, workload.direct(data))
    large_cases()
    check(boundary, 1508)
    print("Passed 30 generated, 420 randomized, targeted edge cases and two large cases.")


if __name__ == "__main__":
    main()
