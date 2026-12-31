"""Check the fixed fare calculation against the supplied comprehension."""

from importlib.util import module_from_spec, spec_from_file_location
import os
from random import Random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("rail_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(data, expected):
    before = data.copy()
    result = solve(data)
    assert type(result) is int
    assert result == expected, (result, expected)
    assert data == before


def compare(direct, data, hand=None):
    expected = direct(data)
    if hand is not None:
        assert expected == hand
    check(data, expected)


def boundaries(direct):
    # The two prices cancel, but the seat charge applies twice.
    data = {
        "parties": ((10, 2, 0, 4), (10, -1, 2, 0), (10, 3, 1, 0)),
        "legs": ((90, 10, 2, 3), (90, 10, -1, 1)),
        "fares": ((90, 5, 2, 7), (90, -5, -2, -7)),
    }
    compare(direct, data, 70)
    compare(direct, dict(data, legs=data["legs"][:1]), 84)
    compare(direct, dict(data, legs=((90, 10, 0, 9),)), 0)
    compare(direct, dict(data, legs=((89, 10, 5, 6),)), 0)
    compare(direct, dict(data, legs=data["legs"] * 2), 140)
    compare(direct, dict(data, parties=((10, 1, 2, 3), (10, -1, -2, -3))), 0)
    compare(direct, dict(data, fares=((90, 0, 0, 0),)), 35)
    compare(direct, dict(data, fares=((90, 0, 0, 0),) * 3), 105)
    compare(direct, dict(data, fares=((10, 9, 8, 7),)), 0)
    for name in data:
        compare(direct, {**data, name: ()}, 0)
    # Reuse the dictionary after changing one tuple, then restore it.
    original = data["legs"]
    data["legs"] = ((90, 10, -1, -3), (90, 99, 2, 3))
    compare(direct, data, 42)
    data["legs"] = original
    compare(direct, data, 70)


def arbitrary(seed):
    rng = Random(439 + seed)
    special = (-1_000_000, -9, -1, 0, 0, 1, 7, 1_000_000)

    def number():
        if rng.randrange(3):
            return rng.choice(special)
        return rng.randint(-1_000_000, 1_000_000)

    outings = [number() for _ in range(1 + rng.randrange(4))]
    codes = [number() for _ in range(1 + rng.randrange(4))]
    data = {}
    for name in ("parties", "legs", "fares"):
        length = rng.randint(1, 7)
        if seed % 13 == 0 and name == rng.choice(("parties", "legs", "fares")):
            length = 0
        rows = []
        for i in range(length):
            if i and rng.randrange(4) == 0:
                rows.append(rng.choice(rows))
                continue
            if seed % 11 == 0:
                rows.append((rng.choice(special),) * 4)
                continue
            # Most cases have a guaranteed matching triple. The remaining
            # rows mix overlapping and unrelated keys.
            if not i and seed % 3:
                outing, code = outings[0], codes[0]
            else:
                outing = rng.choice(outings) if rng.randrange(4) else number()
                code = rng.choice(codes) if rng.randrange(4) else number()
            if name == "legs":
                row = (code, outing, number(), number())
            else:
                first = outing if name == "parties" else code
                row = (first, number(), number(), number())
            rows.append(row)
        rng.shuffle(rows)
        data[name] = tuple(rows)
    return data


def closed_forms():
    n, m = 8192, 1_000_000
    # Every party has m seats. Opposite journey counts cancel the base
    # fares, leaving m journeys at an m-pence supplement per pair of legs.
    dense = {
        "parties": ((7, m, 0, -m), (7, 0, m, 2)) * (n // 2),
        "fares": ((3, m, -m, 1), (3, m, 0, 3)) * (n // 2),
        "legs": ((3, 7, m, m), (3, 7, -m, 0)) * (n // 2),
    }
    check(dense, n * n * (n // 2) * m**3)
    # Exactly one matched triple per outing. Reverse the prices to ensure
    # that positions convey no information about fare codes.
    sparse = {
        "parties": tuple((i, 1, 1, 1) for i in range(n)),
        "fares": tuple((-i, 2, 3, 4) for i in reversed(range(n))),
        "legs": tuple((-i, i, 1, 1) for i in range(n)),
    }
    check(sparse, 11 * n)


if __name__ == "__main__":
    application = load_workload(sys.argv[1])
    boundaries(application.direct)
    for seed in (0, 3, 39, -44, 9728):
        for size in (1, 2, 5, 8, 9, 16, 24, 40):
            compare(application.direct, application.generate(seed, size))
    for seed in range(640):
        compare(application.direct, arbitrary(seed))
    closed_forms()
    print("Boundary checks, 40 generated inputs, 640 random inputs and two closed forms passed")
