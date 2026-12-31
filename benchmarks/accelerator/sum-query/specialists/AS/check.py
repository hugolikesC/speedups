"""Differential checks against the supplied comprehension and dense identities."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from math import prod
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


LIMIT = 1_000_000


def compare(direct, data, known=None):
    assert prod(map(len, data.values())) <= 8192
    original = data.copy()
    expected = direct(data)
    if known is not None:
        assert expected == known, (data, expected, known)
    result = solve(data)
    assert data == original
    assert type(result) is int and result == expected, (data, result, expected)


def arbitrary(rng, lengths):
    def field():
        return rng.choice((-LIMIT, -3, -1, 0, 1, LIMIT, rng.randint(-LIMIT, LIMIT)))

    kit, code = field(), field()

    def rows(n, keys):
        result = []
        for i in range(n):
            if i and rng.randrange(4) == 0:
                result.append(rng.choice(result))
                continue
            if i and rng.randrange(6) == 0:
                result.append((field(),) * 4)
                continue
            row = [field() for _ in range(4)]
            for position, key in keys:
                if not i or rng.randrange(3):
                    row[position] = key
            result.append(tuple(row))
        rng.shuffle(result)
        return tuple(result)

    a, b, c = lengths
    return {"orders": rows(a, ((1, kit),)),
            "contents": rows(b, ((0, kit), (1, code))),
            "catalogue": rows(c, ((0, code),))}


def examples(direct):
    # Unit prices cancel but packet costs do not. Swapping sizes alone
    # reverses the sign. Unmatched padding exercises every reduction order.
    for a, b, c in ((1, 1, 2), (2, 5, 3), (7, 2, 3), (4, 2, 7), (6, 3, 6)):
        for x, y, expected in ((4, 10, -120), (10, 4, 120)):
            data = {
                "orders": ((0, -1, 3, 1),) + ((0, 11, 9, 3),) * (a - 1),
                "contents": ((-1, 7, 2, 7),) + ((13, 19, 1, 2),) * (b - 1),
                "catalogue": ((7, x, 5, 0), (7, y, 0, 5)) + ((17, 4, 3, 1),) * (c - 2),
            }
            compare(direct, data, expected)

    # Two nonadjacent kit 1 rows both contribute. Three kits at 16 cents
    # and one kit returned at 30 cents leave 18 cents.
    data = {
        "orders": ((1, 1, 7, 1), (1, 2, 3, 4), (3, 1, 0, 3), (3, 1, 9, 9)),
        "contents": ((1, 10, 1, 0), (2, 20, 0, 3), (1, 10, 1, 0)),
        "catalogue": ((10, 2, 5, 1), (20, 2, 10, 0)),
    }
    compare(direct, data, 18)


def dense():
    # Every physical combination has the same value. Never call direct here.
    m = LIMIT
    value = -4 * m**2 * (m**2 - m)
    for a, b, c in ((8192, 8192, 8192), (8192, 4096, 6144),
                    (4096, 2048, 8192), (8192, 1, 8192)):
        data = {
            "orders": ((0, -m, -m, m),) * a,
            "contents": ((-m, m, m, -m),) * b,
            "catalogue": ((m, m, m, -m),) * c,
        }
        result = solve(data)
        assert type(result) is int and result == value * a * b * c


def main(path):
    spec = spec_from_file_location("stationery_app", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for seed in (-7, 0, 1, 2, 51):
        for n in (1, 2, 6, 8, 16, 23, 32):
            compare(app.direct, app.generate(seed, n))
    examples(app.direct)
    rng = Random(73190)
    for lengths in product(range(8), repeat=3):
        compare(app.direct, arbitrary(rng, lengths))
    dense()
    print("Passed 35 generated, 11 targeted, 512 random and four dense cases.")


if __name__ == "__main__":
    main(sys.argv[1])
