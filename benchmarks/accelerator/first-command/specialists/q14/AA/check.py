"""Check small stairways literally and verify the cost of one extra flight."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_application(path):
    spec = spec_from_file_location("stairway_application", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python workload")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def flight_cost(params):
    # The last flight has widths f + 1 through 2f, one of each.
    f = params["n"]
    triangular = f * (f + 1) // 2
    squares = f * (f + 1) * (2 * f + 1) // 6
    placements = f * f + triangular
    risers = f * triangular + squares
    # The sum of C(width, 2) telescopes across these consecutive widths.
    lateral = comb(2 * f + 1, 3) - comb(f + 1, 3)
    return (
        placements * params["bedding"]
        + risers * params["climb"]
        + lateral * params["crossing"]
    )


def checked(params):
    before = params.copy()
    actual = solve(params)
    assert type(actual) is int and params == before
    return actual


def main(path):
    app = load_application(path)
    small = 0
    for seed in range(96):
        for n in range(9):
            params = app.generate(seed, n)
            actual = checked(params)
            assert actual == app.direct(params), (seed, n, actual)
            if n == 0:
                assert actual == 0
            if n == 1:
                assert actual == (
                    2 * params["bedding"] + 2 * params["climb"] + params["crossing"]
                )
            small += 1

    # No literal loops for large sizes. Check both a different whole-job
    # formula and the independently counted increment between two jobs.
    large = 0
    for seed in (-1, 0, 15, 16, 31, 32, 47, 48, 63, 64, 79, 80, 95, 10**20 + 13):
        for n in (97, 2**31 - 1, 2**32 + 1, 10**12 - 1, 10**12):
            params = app.generate(seed, n)
            total = checked(params)
            previous = checked(app.generate(seed, n - 1))
            assert total == app.specialist(params), (seed, n)
            assert total - previous == flight_cost(params), (seed, n)
            large += 1
    print("Passed", small, "literal and", large, "increment checks")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("provide the workload as the only argument")
    main(sys.argv[1])
