"""Compare with the original comprehension on tiny inputs only."""

import importlib.util
import sys
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


NAMES = ("events", "packages", "quotes", "shipping")
M = 1_000_000


def compare(app, data):
    before = dict(data)
    assert prod(map(len, data.values())) <= 4096
    expected = app.direct(data)
    result = solve(data)
    assert type(result) is int and result == expected, (data, expected, result)
    assert before == data
    return result


def generated(app):
    for seed in (0, 1, 2, 17):
        for n in (1, 3, 6, 9, 16, 21):
            compare(app, app.generate(seed, n))


def arbitrary(app, seed):
    rng = Random(seed)
    special = (-M, M, 1, -1, 0, 0)
    data = {}
    sizes = rng.sample(range(1, 7), 4)
    if seed % 11 == 0:
        sizes[seed % 4] = 0
    for name, length in zip(NAMES, sizes):
        rows = []
        for _ in range(length):
            mode = rng.randrange(5)
            if rows and mode == 0:
                rows.append(rng.choice(rows))
            elif mode == 1:
                rows.append((rng.choice(special),) * 4)
            elif mode == 2:
                rows.append(tuple(rng.randint(-M, M) for _ in range(4)))
            else:
                rows.append(tuple(rng.choice(special) for _ in range(4)))
        rng.shuffle(rows)
        data[name] = tuple(rows)
    compare(app, data)


def fixed(app):
    data = {"events": ((2, 1, 1, 1),),
            "packages": ((3, 1, 4, 1800),),
            "quotes": ((20, 150, 5, 500),),
            "shipping": ((40, 300, 600, 3),)}
    assert compare(app, data) == 1390
    for name in NAMES:
        assert compare(app, {**data, name: ()}) == 0
        assert compare(app, {**data, name: data[name] * 5}) == 5 * 1390
    # Cancelling set counts still leave paid revenue, parcels and lab setup.
    data["events"] = ((3, -3, 2, 0),)
    assert compare(app, data) == 3 * 1800 - 2 * 300 - 500


def large():
    # Each event prints M sets at M squared cents apiece. The signed parcels
    # cancel, setup credits M and just one event in each pair earns revenue.
    data = {
        "events": ((M, 0, M, -M), (0, M, -M, M)) * 4096,
        "packages": ((M, -M, M, M),) * 8191,
        "quotes": ((M, 1, 1, -M),) * 4097,
        "shipping": ((0, M, M, -M),) * 6177,
    }
    expected = (M ** 2 - 2 * M ** 3 + 2 * M) * 4096 * 8191 * 4097 * 6177
    result = solve(data)
    assert type(result) is int and result == expected and result < -(2 ** 63)


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("photo_orders", sys.argv[1])
    application = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(application)
    generated(application)
    fixed(application)
    for trial in range(384):
        arbitrary(application, trial)
    large()
    print("Passed 24 application cases, 384 arbitrary cases, fixed cases and the large identity.")
