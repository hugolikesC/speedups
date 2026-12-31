"""Compare complete batches and both routes through the press calculation."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def same(got, expected):
    assert type(got) is type(expected) and got == expected
    if type(expected) is tuple:
        for x, y in zip(got, expected):
            same(x, y)


def check(app):
    for size in range(129):
        jobs = app.generate(37 * size - 999, size)
        same(solve(jobs), tuple(app.direct(*job) for job in jobs))

    for seed in range(20):
        for kind, source, data in app.generate(seed, 4):
            if kind == "walk":
                nxt, costs, _ = data
                length = len(nxt)
                queries = tuple((i, k) for i in (0, nxt[-1], length - 1)
                                for k in (0, length - i - 1, length - i, length - i + 1, 200))
                samples = (queries,) + tuple((q,) for q in queries)
                jobs = tuple((kind, source, (nxt, costs, qs)) for qs in samples)
            elif kind == "step":
                state, schedule, _ = data
                jobs = tuple((kind, source, (state, schedule, weeks))
                             for weeks in (*range(10), 119, 120))
            else:
                continue
            same(solve(jobs), tuple(app.direct(*job) for job in jobs))
    print("Checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    spec = importlib.util.spec_from_file_location("publisher_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
