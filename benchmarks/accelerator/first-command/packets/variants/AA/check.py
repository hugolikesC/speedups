"""Differential checks for the pottery batch."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def load(path):
    spec = importlib.util.spec_from_file_location("studio", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def exact(got, want):
    assert type(got) is type(want) and got == want, (got, want)
    if type(want) is tuple:
        for item, expected in zip(got, want):
            exact(item, expected)


def check(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    actual = solve(jobs)
    exact(actual, expected)


def main(path):
    app = load(path)
    check(app, ())
    schedules = {}
    for count in range(1, 129):
        jobs = app.generate((-1)**count * count * 1937, count)
        check(app, jobs)
        for kind, _, data in jobs:
            if kind == "step":
                schedules[len(data[1])] = data[:2]
    assert set(schedules) == {3, 4}
    for width, (initial, schedule) in schedules.items():
        for start in range(width):
            phases = schedule[start:] + schedule[:start]
            ticks = (*range(2 * width + 4), 116, 117, 118, 119, 120)
            check(app, tuple(("step", "", (initial, phases, t)) for t in ticks))

    # Stop on a feeder, exactly at the loop, in the wrap, and after full laps.
    path = (1, 2, 3, 4, 5, 0, 3, 6, 7)
    times = (20, 3, 8, 6, 4, 9, 5, 7, 10)
    for start in range(len(path)):
        queries = tuple((start, t) for t in (1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 119, 120))
        check(app, (("walk", "", (path, times, queries)),))
    print("All batch sizes, phase rotations and route checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass only the path to workload.py.")
    main(sys.argv[1])
