"""Compare small orders literally and larger orders by individual bay scans."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from specialist import solve


def per_bay(data):
    # Recheck each lot against each bay. Never enumerate combinations.
    def available(rows, accepts):
        return sum(c*u-i for key, c, u, i in rows if accepts(key))

    answer = 0
    for depth, span, thickness, count in data["shelves"]:
        lining = available(data["liners"], lambda value: value == depth)
        rail = available(data["rails"], lambda value: value >= span)
        mounts = available(data["kits"], lambda value: value == thickness)
        answer += count * lining * rail * mounts
    return answer


def verify(data, expected):
    snapshot = data.copy()
    actual = solve(data)
    assert type(actual) is int and actual == expected and data == snapshot
    reversed_rows = {k: v[::-1] for k, v in data.items()}
    assert solve(reversed_rows) == expected


def main(path):
    spec = importlib.util.spec_from_file_location("shelf_orders", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)

    tiny = 0
    for size in range(1, 10):
        for seed in range(-12, 12):
            data = app.generate(seed, size)
            expected = app.direct(data)
            verify(data, expected)
            assert per_bay(data) == expected
            tiny += 1

    # Only the long rail serves the second bay. Both rail lots serve the first.
    order = {
        "shelves": ((200, 750, 18, 2), (250, 900, 22, 3)),
        "liners": ((250, 1, 4, 2), (200, 1, 4, 1)),
        "rails": ((750, 1, 5, 1), (1200, 1, 5, 3)),
        "kits": ((18, 1, 6, 2), (22, 1, 6, 4)),
    }
    hand = 2*3*6*4 + 3*2*2*2
    assert app.direct(order) == hand == 168
    verify(order, hand)

    for size in (53, 54, 55, 93, 128):
        for seed in (1, 45, -19):
            data = app.generate(seed, size)
            verify(data, per_bay(data))

    # Repeating each independent population k times scales the answer by k^4.
    full = {
        "shelves": ((350, 1200, 25, 6),),
        "liners": ((350, 3, 8, 0),),
        "rails": ((1200, 3, 12, 0),),
        "kits": ((25, 3, 20, 0),),
    }
    single = app.direct(full)
    assert single == 6 * 24 * 36 * 60
    for copies in (1, 2, 54, 55, 8192):
        verify({key: rows * copies for key, rows in full.items()}, single * copies**4)
    assert single * 8192**4 > 2**64
    print(tiny, "literal comparisons plus profile, ordering and multiplicity checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply the designated workload module")
    main(sys.argv[1])
