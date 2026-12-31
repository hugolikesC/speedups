"""Check the solver against the designated workload and counting identities."""

from importlib.util import module_from_spec, spec_from_file_location
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from specialist import solve


def compare(direct, data):
    expected = direct(data)
    actual = solve(data)
    assert type(actual) is type(expected) is int and actual == expected
    return actual


def main(path):
    spec = spec_from_file_location("catalogue", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)

    for size in range(13):
        for seed in range(12):
            data = workload.generate(seed, size)
            expected = compare(workload.direct, data)
            assert solve({name: rows[::-1] for name, rows in data.items()}) == expected

    # The required depth already includes clearance. Equality suffices.
    exact = dict(plans=((14, 3, 10, 4),), bays=((14, 2, 3, 3),), waves=((1, 1, 1, 1),))
    assert compare(workload.direct, exact) == 64
    short = dict(exact, bays=((12, 2, 3, 3),))
    assert compare(workload.direct, short) == 0
    largest = dict(plans=((34, 7, 30, 4),), bays=((35, 6, 20, 25),), waves=((4, 5, 3, 3),))
    assert compare(workload.direct, largest) == 19080
    smallest = dict(plans=((10, 3, 8, 2),), bays=((12, 2, 3, 3),), waves=((1, 1, 1, 1),))
    assert compare(workload.direct, smallest) == 56

    for data in (exact, short, largest, smallest):
        for size in (5, 6):
            copies = {key: rows * size for key, rows in data.items()}
            assert compare(workload.direct, copies) == solve(data) * size**3
        for key in data:
            assert compare(workload.direct, dict(data, **{key: ()})) == 0

    # Sum over disjoint subcatalogues in each dimension independently.
    data = workload.generate(117, 257)
    total = solve(data)
    for key, rows in data.items():
        left = dict(data, **{key: rows[::2]})
        right = dict(data, **{key: rows[1::2]})
        assert solve(left) + solve(right) == total
        assert solve(dict(data, **{key: rows * 2})) == 2 * total
    print("All checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path")
    main(sys.argv[1])
