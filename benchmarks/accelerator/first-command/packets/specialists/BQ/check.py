"""Differential checks and depot-specific invariants."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def same(actual, expected):
    assert type(actual) is type(expected) and actual == expected
    if type(expected) is tuple:
        for a, b in zip(actual, expected):
            same(a, b)


def compare(app, jobs):
    original = tuple((kind, source, data.copy() if type(data) is dict else data)
                     for kind, source, data in jobs)
    expected = tuple(app.direct(*job) for job in jobs)
    result = solve(jobs)
    same(result, expected)
    assert jobs == original
    middle = len(jobs) // 2
    same(solve(jobs[:middle]) + solve(jobs[middle:]), result)
    for (kind, _, data), value in zip(jobs, result):
        if kind == "step":
            assert sum(value) == sum(data[0]) and min(value) >= 0
    return result


def edge_cases(app):
    orders = ((400, 2, 3, 1), (401, 1, 1, 1), (400, 1, 1, 0))
    tariffs = ((400, 150, 700, 50), (401, 800, 3000, 800))
    sale = ("sum", app.SUM_SOURCE, {"orders": orders, "tariffs": tariffs})
    repeated = ("sum", app.SUM_SOURCE, {"orders": orders * 2, "tariffs": tariffs})
    same(compare(app, (sale, repeated)), (8300, 16600))

    # Regroup by total hire length and sum all possible coaching lengths.
    for n in (0, *range(5, 19)):
        data = {"n": n, "fee": 150, "hourly": 700, "coach": 1000}
        total = sum((n - length + 1) * (length * (150 + 700 * length)
                    + 1000 * length * (length + 1) // 2) for length in range(1, n + 1))
        same(compare(app, (("ranges", app.RANGES_SOURCE, data),)), (total,))

    state = (10, 1, 2, 3)
    schedule = tuple(((1, 0, 0, 1, -q), (0, 0, 0, 0, q),
                      (0, 1, 0, 0, 0), (0, 0, 1, 0, 0)) for q in (4, 0, 2))
    fleet = tuple(("step", "", (state, schedule, t)) for t in (0, 1, 2, 3, 4, 119, 120))
    same(compare(app, fleet), (state, (9, 4, 1, 2), (11, 0, 4, 1), (10, 2, 0, 4),
                               (10, 4, 2, 0), (10, 0, 4, 2), (10, 2, 0, 4)))

    queries = ((5, 0), (5, 2), (5, 3), (5, 4), (2, 3), (1, 200), (5, 200))
    shuttle = ("walk", "", ((1, 2, 0, 2, 3, 4), (3, 5, 7, 11, 13, 17), queries))
    same(compare(app, (shuttle,)), (((5, 0), (3, 30), (2, 41), (0, 48),
                                     (2, 15), (0, 1002), (1, 1026)),))


def check(app):
    edge_cases(app)
    for seed in range(160):
        compare(app, app.generate(seed * 7919 - 31, 1 + seed % 11))
    compare(app, app.generate(4, 0))
    for seed in (-91, 0, 1234567, 10**35 + 5):
        jobs = app.generate(seed, 128)
        expected = compare(app, jobs)
        same(solve(jobs[::-1]), expected[::-1])
    print("Depot checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    spec = importlib.util.spec_from_file_location("depot_workload", sys.argv[1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)
