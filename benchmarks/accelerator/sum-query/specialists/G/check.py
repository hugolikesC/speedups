"""Compare the specialized calculation to the supplied comprehension."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


NAMES = ("trips", "bikes", "racks", "vans")
LIMIT = 1_000_000


def verify(direct, data, hand=None):
    assert prod(max(1, len(table)) for table in data.values()) <= 5000
    original = data.copy()
    expected = direct(data)
    if hand is not None:
        assert expected == hand
    result = solve(data)
    assert type(result) is int and result == expected, (data, result, expected)
    assert original == data
    reversed_rows = {key: rows[::-1] for key, rows in data.items()}
    assert solve(reversed_rows) == expected


def random_input(seed):
    rng = Random(seed)
    pool = (-LIMIT, -999999, -2, -1, 0, 0, 1, 9, LIMIT)
    data = {}
    for name in NAMES:
        rows = []
        for _ in range(rng.randint(1, 5)):
            if rows and rng.randrange(4) == 0:
                row = rng.choice(rows)
            elif rng.randrange(5) == 0:
                row = (rng.choice(pool),) * 4
            elif seed % 2:
                row = tuple(rng.choice(pool) for _ in range(4))
            else:
                row = tuple(rng.randint(-LIMIT, LIMIT) for _ in range(4))
            rows.append(row)
        rng.shuffle(rows)
        data[name] = tuple(rows)
    if seed % 13 == 0:
        data[rng.choice(NAMES)] = ()
    return data


def controls(direct):
    # Rider and rack counts cancel, but neither sum of day products does.
    data = {
        "trips": ((5, 3, 2, 0), (-5, 1, -2, 0)),
        "bikes": ((0, 1, 7, 0),),
        "racks": ((0, -2, 11, 2), (0, 0, 2, 0)),
        "vans": ((0, 0, 5, 2),),
    }
    verify(direct, data, 192)
    for missing in NAMES:
        verify(direct, {**data, missing: ()}, 0)

    # A zero accessory bill still repeats the other charges for each tariff.
    data["trips"] = ((1, 1, 0, 0),)
    verify(direct, data, 6)
    data["racks"] *= 3
    verify(direct, data, 18)

    # One combination costs 2m³ + 4m² + 2m. Repeat every row 8192 times.
    m = LIMIT
    row = (m, m, m, m)
    per_choice = 2 * m * (m + 1) ** 2
    verify(direct, {key: (row,) for key in NAMES}, per_choice)
    result = solve({key: (row,) * 8192 for key in NAMES})
    assert type(result) is int and result == per_choice * 8192 ** 4


def main():
    spec = spec_from_file_location("rental_workload", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in (0, 1, 16, 83, 299):
        for n in (1, 3, 9, 16, 35, 49):
            verify(workload.direct, workload.generate(seed, n))
    for seed in range(384):
        verify(workload.direct, random_input(seed))
    controls(workload.direct)
    print("Passed 30 application cases, 384 random cases and closed-form controls.")


if __name__ == "__main__":
    main()
