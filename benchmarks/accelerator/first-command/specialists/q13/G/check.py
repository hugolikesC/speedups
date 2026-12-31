"""Exact checks for interchangeable stand components."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("stand_lots", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def grouped(data):
    # Enumerate distinct height errors only, at most 7 * 11 * 7 triples.
    def counts(key):
        totals = {}
        for _, qty, _, error in data[key]:
            totals[error] = totals.get(error, 0) + qty
        return totals.items()

    bases, posts, desks = (counts(k) for k in ("bases", "posts", "desks"))
    return sum(qb * qp * qd * (b + p - d)**2
               for b, qb in bases for p, qp in posts for d, qd in desks)


def check(data, expected):
    original = dict(data)
    value = solve(data)
    assert type(value) is int and value == expected, (value, expected)
    assert data == original


def single(b, p, d, qty):
    return {"bases": ((1, qty, 200 + b, b),),
            "posts": ((1, qty, 930 + p, p),),
            "desks": ((1, qty, 130 + d, d),)}


def main(path):
    app = load_workload(path)
    for n in range(1, 15):
        for seed in (None, -1, *range(12)):
            data = app.generate(seed, n)
            expected = app.direct(data)
            check(data, expected)
            check({k: rows[::-1] for k, rows in data.items()}, expected)
            # Duplicating lots in all three populations multiplies supply
            # combinations by eight, including when a bin threshold changes.
            check({k: rows * 2 for k, rows in data.items()}, 8 * expected)

    for b, p, d, expected in ((0, 0, 0, 0), (3, -5, -2, 0),
                              (3, 5, -3, 121), (-3, -5, 3, 121), (1, 2, 1, 4)):
        data = single(b, p, d, 24)
        check(data, expected * 24**3)
        check({k: rows * 16 for k, rows in data.items()}, expected * (24 * 16)**3)

    large = app.generate(17461, 8192)
    check(large, grouped(large))
    # Reflect deviations around the nominal dimensions. Each assembly's
    # signed error changes sign while its squared error stays constant.
    mirror = {k: tuple((jig, qty, length - 2 * error, -error)
                       for jig, qty, length, error in rows)
              for k, rows in large.items()}
    check(mirror, grouped(large))
    print("All direct, grouped and invariant checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload.py as the only argument.")
    main(sys.argv[1])
