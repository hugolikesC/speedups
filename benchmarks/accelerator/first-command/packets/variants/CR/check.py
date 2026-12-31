"""Check the complete ordered answers against the parcel workload."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            compare(a, b)
    else:
        assert type(actual) is int and actual == expected, (actual, expected)


def check(workload):
    compare(solve(()), ())
    samples = {}
    routes = {}
    for count in range(1, 129):
        seed = 23 * count - 901
        jobs = workload.generate(seed, count)
        expected = tuple(workload.direct(*job) for job in jobs)
        compare(solve(jobs), expected)
        assert jobs == workload.generate(seed, count)
        for kind, _, data in jobs:
            if kind == "step":
                state, plan, _ = data
                samples[len(state), len(plan)] = state, plan
            elif kind == "walk":
                nxt, cost, _ = data
                routes[len(nxt)] = nxt, cost

    assert len(samples) == 16 and len(routes) == 17
    for state, plan in samples.values():
        jobs = tuple(("step", "", (state, plan, days))
                     for days in (0, 1, 2, 3, 4, 5, 119, 120))
        compare(solve(jobs), tuple(workload.direct(*job) for job in jobs))
    for n, (nxt, cost) in routes.items():
        lengths = (0, 1, n - 1, n, n + 1, 2 * n, 200)
        for start in range(n):
            queries = tuple((start, t) for t in lengths)
            job = ("walk", "", (nxt, cost, queries))
            compare(solve((job,)), (workload.direct(*job),))


if __name__ == "__main__":
    path, = sys.argv[1:]
    spec = importlib.util.spec_from_file_location("workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)
