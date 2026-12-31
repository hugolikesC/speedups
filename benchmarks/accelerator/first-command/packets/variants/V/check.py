"""Exact checks against the four literal warehouse calculations."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import solve


def check_result(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            check_result(a, b)
    else:
        assert type(expected) is int and got == expected


def compare(workload, jobs):
    expected = tuple(workload.direct(*job) for job in jobs)
    check_result(solve(jobs), expected)
    check_result(solve(jobs[::-1]), expected[::-1])


def run(path):
    spec = importlib.util.spec_from_file_location("warehouse", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    schedules = set()
    for count in range(1, 129):
        jobs = workload.generate(137 * count + 19, count)
        compare(workload, jobs)
        for kind, source, data in jobs:
            if kind == "step":
                state, moves, _ = data
                key = tuple((move[2][2], move[3][2]) for move in moves)
                if key in schedules or len(schedules) >= 24:
                    continue
                schedules.add(key)
                # Cross all phase boundaries and the four-pass closure.
                compare(workload, tuple((kind, source, (state, moves, ticks))
                                        for ticks in range(4 * len(moves) + 2)))
    assert len(schedules) == 24
    # Intermix multiple consecutive transfers to check route buffer reuse.
    transfers = tuple(job for job in jobs if job[0] == "sum")
    compare(workload, transfers)
    compare(workload, ())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload file as the only argument.")
    run(sys.argv[1])
    print("Checks passed.")
