"""Compare the shipping specialist with the supplied comprehension."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def check(data, expected):
    before = data.copy()
    answer = solve(data)
    assert type(answer) is int and answer == expected, (answer, expected)
    assert data == before


def arbitrary(rng, index):
    # Build independent tables with matching, sparse and disjoint keys.
    limit = 1_000_000
    boundary = (-limit, -2, -1, 0, 1, 2, limit)
    mode = index % 4
    keys = (boundary, (-1, -2), (rng.choice(boundary),), None)[mode]

    def value():
        if rng.randrange(3):
            return rng.choice(boundary)
        return rng.randint(-limit, limit)

    def table(key_columns):
        rows = []
        for _ in range(rng.randint(1, 6)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            else:
                rows.append(tuple(
                    rng.choice(keys) if field < key_columns and keys else value()
                    for field in range(4)
                ))
        rng.shuffle(rows)
        return tuple(rows)

    return {
        "deliveries": table(2),
        "tariffs": table(1),
        "order_lines": table(2),
        "cartons": table(1),
    }


def main(path):
    spec = spec_from_file_location("furniture_application", path)
    application = module_from_spec(spec)
    spec.loader.exec_module(application)

    for seed in (0, 1, 2, 13, 58):
        for n in (1, 2, 5, 16, 37):
            data = application.generate(seed, n)
            check(data, application.direct(data))

    rng = Random(614733)
    for i in range(400):
        data = arbitrary(rng, i)
        if i % 13 == 0:
            data[rng.choice(tuple(data))] = ()
        check(data, application.direct(data))

    # Separate runs of one SKU cancel in copies but leave mass and cost.
    # Opposite rates still repeat packing costs. A third zone has no rate.
    tricky = {
        "deliveries": ((1, -2, 4, -3), (1, -1, 2, 1), (1, 0, 1, 0)),
        "tariffs": ((-2, 9, 7, 4), (-1, 0, 1, 0), (-2, -9, -7, -4)),
        "order_lines": ((1, 4, 2, 19), (1, 4, 2, 19)),
        "cartons": ((4, 2, 8, 7), (7, 1, 5, 1), (4, -2, 3, 2)),
    }
    assert application.direct(tricky) == 160
    check(tricky, 160)
    for name in tricky:
        empty = dict(tricky)
        empty[name] = ()
        check(empty, application.direct(empty))

    # Every row matches every compatible row. Each of n**4 choices has
    # m**2 copies and a unit charge of m**3 + 2*m**2 - m.
    n, m = 8192, 1_000_000
    dense = {
        "deliveries": ((7, 9, m, -m),) * n,
        "tariffs": ((9, -m, m, m),) * n,
        "order_lines": ((7, 3, m, -m),) * n,
        "cartons": ((3, m, m, m),) * n,
    }
    check(dense, n**4 * m**2 * (m**3 + 2*m**2 - m))
    check(tricky, 160)
    print("Passed 25 generated, 400 random, cancellation, empty and dense cases")


if __name__ == "__main__":
    main(sys.argv[1])
