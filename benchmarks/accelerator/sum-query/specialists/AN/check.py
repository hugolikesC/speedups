"""Compare the fixed moving calculation with the original comprehension."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


BOUND = 1000000
NAMES = ("manifest", "models", "linings", "legs")


def compare(app, data):
    before = data.copy()
    expected = app.direct(data)
    result = solve(data)
    assert type(result) is int and result == expected, (data, result, expected)
    assert data == before
    assert all(data[name] is before[name] for name in NAMES)


def shuffled(rng, rows):
    rng.shuffle(rows)
    return tuple(rows)


def random_input(rng, i):
    # Independent physical rows, with frequent join hits and occasional outliers.
    keys = (-BOUND, -1, 0, 2, BOUND)[:1 + i % 5]

    def key():
        return rng.randint(-BOUND, BOUND) if rng.randrange(9) == 0 else rng.choice(keys)

    def value():
        return rng.choice((-BOUND, -5, -1, 0, 1, 3, BOUND, rng.randint(-BOUND, BOUND)))

    def row(table):
        if table == "manifest":
            return key(), key(), value(), key()
        if table == "legs":
            return value(), value(), key(), value()
        if rng.randrange(5) == 0:
            v = value()
            return key(), v, v, v
        return key(), value(), value(), value()

    data = {}
    sizes = [rng.randint(1, 6) for _ in NAMES]
    if i % 10 == 0:
        sizes[(i // 10) % 4] = 0
    elif i % 10 == 1:
        sizes = [rng.randint(12, 16), 2, 2, 4]
    for table, size in zip(NAMES, sizes):
        rows = []
        for _ in range(size):
            rows.append(rng.choice(rows) if rows and rng.randrange(4) == 0 else row(table))
        data[table] = shuffled(rng, rows)
    return data


def targeted(app):
    # Crossing the table-building threshold must preserve every multiplicity.
    data = {
        "models": ((4, 10, -8, 7), (4, -9, 8, 0)),
        "linings": ((2, -4, -2, 3), (2, 0, 1, 1)),
        "legs": ((0, 0, -1, 8), (9, 8, -1, -3), (4, 5, 0, -4)),
        "manifest": ((-1, 4, 3, 2), (0, 4, -4, 2), (1, 4, 5, 2),
                     (-1, 3, 8, 2), (-1, 4, 7, 3)),
    }
    for n in (1, 5, 11, 12, 13):
        compare(app, dict(data, manifest=(data["manifest"] * 3)[:n]))
    for key in NAMES:
        compare(app, {**data, key: ()})
    for name in ("models", "linings"):
        compare(app, {**data, name: data[name][:1]})
    compare(app, dict(data, legs=((0, 0, -1, 9), (0, 0, -1, -9))))
    compare(app, dict(data, manifest=((-1, 4, 1, 2), (-1, 4, -1, 2))))


def dense():
    # Every choice survives. The three usable spans are 3B, -3B, 3B.
    n = 8192
    b = BOUND
    data = {
        "manifest": ((-b, 0, b, 2),) * n,
        "models": ((0, b, -b, b),) * n,
        "linings": ((2, -b, b, -b),) * n,
        "legs": ((1, 1, -b, b),) * n,
    }
    expected = -27 * b**5 * n**4
    result = solve(data)
    assert type(result) is int and result == expected and result < -(2**63)
    data["legs"] = ((1, 1, -b, b), (1, 1, -b, -b)) * (n // 2)
    result = solve(data)
    assert type(result) is int and result == 0


def main():
    spec = spec_from_file_location("moving_application", sys.argv[1])
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (0, 1, 2, 67, 1967):
        for n in (1, 3, 8, 15, 31, 119, 120, 139):
            compare(app, app.generate(seed, n))
    rng = Random(271920)
    for i in range(360):
        compare(app, random_input(rng, i))
    targeted(app)
    dense()
    print("Passed 40 application cases, 360 random cases, 13 targeted cases and two dense checks.")


if __name__ == "__main__":
    main()
