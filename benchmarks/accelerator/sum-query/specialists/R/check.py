"""Compare with the original cafeteria comprehension and large closed forms."""

import random
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


NAMES = ("entrees", "sides", "drinks")
M = 1_000_000


def verify(data, expected):
    result = solve(data)
    assert type(result) is int
    assert result == expected, (result, expected)


def random_input(seed):
    rng = random.Random(seed)
    data = {}
    for name in NAMES:
        rows = []
        for _ in range(rng.randint(1, 7)):
            if rows and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
            elif rng.randrange(4) == 0:
                rows.append((rng.choice((-M, -1, 0, 1, M)),) * 4)
            else:
                rows.append(tuple(rng.choice((-M, -1, 0, 1, M, rng.randint(-M, M)))
                                  for _ in range(4)))
        rng.shuffle(rows)
        data[name] = tuple(rows)
    if seed % 11 == 0:
        data[rng.choice(NAMES)] = ()
    return data


def cancellation(direct):
    pair = ((12, 0, 0, 1), (2, 0, 0, -1))
    for i in range(3):
        tables = [((0, 0, 0, 3),), ((0, 0, 0, -2),)]
        tables.insert(i, pair)
        data = dict(zip(NAMES, tables))
        assert direct(data) == -1200
        verify(data, -1200)
        data[NAMES[(i + 1) % 3]] = pair
        assert direct(data) == 0
        verify(data, 0)
        data[NAMES[i]] = ()
        verify(data, 0)


def large():
    n = 8192
    full = ((M, -M, -M, M),) * n
    data = dict.fromkeys(NAMES, full)
    # Each category contributes 22M cents before the one discount.
    verify(data, (66 * M - 300) * (n * M)**3)

    # Every opposed pair contributes 200 and zero net votes, so neither
    # the discount nor either remaining category's own costs affect the sum.
    data["entrees"] = ((12, 0, 0, 1), (2, 0, 0, -1)) * (n // 2)
    verify(data, 200 * (n // 2) * (n * M)**2)


def main(path):
    spec = spec_from_file_location("monthly_menu", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (0, 9, 83, 451):
        for n in (1, 2, 5, 11, 16, 25):
            data = app.generate(seed, n)
            verify(data, app.direct(data))
    for seed in range(360):
        data = random_input(seed)
        verify(data, app.direct(data))
    cancellation(app.direct)
    large()
    print("24 application cases, 360 random trials, cancellation and large checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
