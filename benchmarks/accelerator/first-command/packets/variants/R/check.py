"""Compare all output positions, including nested tuple and integer types."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import solve


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def check(path):
    spec = importlib.util.spec_from_file_location("festival", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)

    def compare(jobs):
        expected = tuple(app.direct(*job) for job in jobs)
        same(solve(jobs), expected)

    turns = set()
    for count in range(1, 129):
        jobs = app.generate((count - 64) * 1234567891, count)
        compare(jobs)
        for kind, _, data in jobs:
            if kind == "step":
                _, schedule, ticks = data
                turns.add((len(schedule), bool(schedule[0][1][4]), ticks % len(schedule)))
    assert len(turns) == 2 + 3 + 3 + 4

    # Switch repeatedly between a long cycle and two nodes. Exercise both
    # sides of the single-query cutoff and stops on an unindexed entrance.
    full = ("walk", "", (tuple(range(1, 40)) + (0,), tuple(range(10, 50)),
                          ((39, 200), (1, 0), (39, 40), (1, 39))))
    tiny = tuple(("walk", "", ((1, 0), (19, 32), ((1, ticks),)))
                 for ticks in (0, 4, 5, 200))
    merge = ("walk", "", ((1, 0, 1, 2, 2), (16, 30, 24, 12, 31),
                           ((0, 0), (3, 1), (3, 2), (4, 199), (0, 0))))
    mixed = (full,) + tiny + (merge, full)
    compare(mixed)
    compare(mixed[::-1])
    print("All batch sizes and route boundaries passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the application workload.py path")
    check(sys.argv[1])
