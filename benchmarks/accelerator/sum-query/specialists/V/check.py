"""Check the camping specialist against the original comprehension."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


TABLES = ("itineraries", "campsites", "rentals", "packages")
LIMIT = 1_000_000


def random_input(seed):
    rng = Random(seed)
    special = (-LIMIT, -31, -1, 0, 1, 7, LIMIT)
    names = list(TABLES)
    rng.shuffle(names)
    data = {}
    for name in names:
        rows = []
        for _ in range(rng.randint(1, 5)):
            kind = rng.randrange(4)
            if kind == 0 and rows:
                row = rng.choice(rows)
            elif kind == 1:
                x = rng.choice(special)
                row = x, x, -x, rng.choice(special)
            elif kind == 2:
                row = tuple(rng.choice(special) for _ in range(4))
            else:
                row = tuple(rng.randint(-LIMIT, LIMIT) for _ in range(4))
            rows.append(row)
        rng.shuffle(rows)
        data[name] = tuple(rows)
    if seed % 13 == 0:
        data[TABLES[(seed // 13) % 4]] = ()
    return data


def check_answer(data, expected):
    original = data.copy()
    result = solve(data)
    assert type(result) is int, type(result)
    assert result == expected, (result, expected)
    assert data == original


def compare(data, direct):
    assert prod(map(len, data.values())) <= 4096
    check_answer(data, direct(data))


def check_dense(direct):
    # Opposite signs cancel the separate column totals, but preserve products.
    m = LIMIT
    pairs = {
        "itineraries": ((m, m, -m, 17), (-m, -m, m, 17)),
        "campsites": ((11, m, -m, 3),) * 2,
        "rentals": ((13, m, m, 7), (-13, -m, -m, 7)),
        "packages": ((-m // 2, 19, 17, 11),) * 2,
    }
    # Admission, parking and bedding total 3*m**3/2. Setup costs m**2.
    # Booking, cleaning and delivery exceed the budget by four.
    mean_margin = -(3 * m**3 // 2 + m**2 + 4)
    assert direct(pairs) == mean_margin * 2**4
    size = 8192
    dense = {name: rows * (size // 2) for name, rows in pairs.items()}
    check_answer(dense, mean_margin * size**4)


def main():
    spec = spec_from_file_location("camping_workload", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)

    for seed in (3, 77, 201, 9003):
        for size in (1, 3, 7, 16):
            compare(workload.generate(seed, size), workload.direct)
    for seed in range(256):
        compare(random_input(seed), workload.direct)

    compare(dict.fromkeys(TABLES, ()), workload.direct)
    # Two trips with opposite margins for the same booking sum to zero.
    booking = {
        "itineraries": ((3, 4, 2, 35_000), (3, 4, 2, 21_400)),
        "campsites": ((2000, 300, 100, 500),),
        "rentals": ((2500, 20, 50, 700),),
        "packages": ((400, 300, 500, 800),),
    }
    assert workload.direct(booking) == 0
    check_answer(booking, 0)
    check_dense(workload.direct)
    print("Passed 16 generated cases, 256 random cases, empty and cancelling "
          "inputs, and a dense case with 8192 rows per table.")


if __name__ == "__main__":
    main()
