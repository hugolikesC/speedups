"""Differential checks for the fixed screen-time calculation."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


NAMES = ("titles", "cards", "walls", "runs")
LIMIT = 1_000_000


def load_workload(path):
    spec = spec_from_file_location("book_fair_application", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compare(data, expected):
    saved = data.copy()
    actual = solve(data)
    assert type(actual) is int
    assert actual == expected, (actual, expected, data)
    assert data == saved


def tiny(seed):
    rng = Random(seed)
    extremes = (-LIMIT, -2, -1, 0, 1, 2, LIMIT)
    pool = tuple(rng.choice(extremes) for _ in range(3))
    pool += (rng.randint(-LIMIT, LIMIT),)
    data = {}
    for name in NAMES:
        rows = []
        for _ in range(rng.randint(1, 6)):
            if rows and rng.randrange(5) == 0:
                row = rng.choice(rows)
            elif rng.randrange(6) == 0:
                row = (rng.choice(pool),) * 4
            else:
                row = tuple(rng.randint(-LIMIT, LIMIT) if rng.randrange(4) == 0
                            else rng.choice(pool) for _ in range(4))
            rows.append(row)
        rng.shuffle(rows)
        data[name] = tuple(rows)
    if seed % 8 == 0:
        data[NAMES[(seed // 8) % 4]] = ()
    return data


def hand_checks(direct):
    # Total loops vanish, but the time subtracted for the two fades does not.
    data = {
        "titles": ((4, 9, 0, 0), (4, -9, 1, 0), (5, 99, 2, 0)),
        "cards": ((4, -1, 0, 0), (4, -1, 0, 0), (0, -2, 1, 1)),
        "walls": ((3, -2, 1, 0), (3, -1, -5, 0), (2, 0, 10, 0)),
        "runs": ((3, 1, 3, 0), (3, -1, 1, 0), (8, 1, 4, 0)),
    }
    assert direct(data) == 4 * (-5) * (-2)
    compare(data, 40)
    for name in NAMES:
        compare({**data, name: ()}, 0)
    # Zero dwell still leaves a card contribution. One pixel short excludes it.
    data = {
        "titles": ((0, 0, 0, 0),),
        "cards": ((0, 7, -6, 0),),
        "walls": ((0, 6, 100, 0), (0, 7, 2, 0), (0, 8, 3, 0)),
        "runs": ((0, 4, -1, 0),),
    }
    assert direct(data) == -100
    compare(data, -100)
    compare({**data, "titles": ((1, 0, 0, 0),)}, 0)
    compare({**data, "runs": ((1, 4, -1, 0),)}, 0)


def large_checks():
    # Every physical choice qualifies at the lower height boundary.
    n = 8192
    m = LIMIT
    data = {
        "titles": ((m, -m, 0, 0),) * n,
        "cards": ((m, -m, -m, 0),) * n,
        "walls": ((-m, -m, m, 0),) * n,
        "runs": ((-m, -m, m, 0),) * n,
    }
    compare(data, 3 * m**3 * n**4)

    # At height j the playlist is the sum of 1 through j + 1.
    data = {
        "titles": tuple((i, i + 1, 0, 0) for i in range(n)),
        "cards": tuple((i, i - n, 1, 0) for i in reversed(range(n))),
        "walls": tuple((i, i - n, 1, 0) for i in range(n)),
        "runs": tuple((i, 1, 1, 0) for i in reversed(range(n))),
    }
    compare(data, n * (n + 1) * (n + 2) // 6)


def main():
    app = load_workload(sys.argv[1])
    hand_checks(app.direct)
    for seed in (-17, 0, 1, 2, 37):
        for n in (1, 2, 4, 7, 16, 25):
            data = app.generate(seed, n)
            compare(data, app.direct(data))
    for seed in range(480):
        data = tiny(seed)
        compare(data, app.direct(data))
    large_checks()
    print("Hand cases, 30 application queries, 480 arbitrary queries and two large identities passed")


if __name__ == "__main__":
    main()
