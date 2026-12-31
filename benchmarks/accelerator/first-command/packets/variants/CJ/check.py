"""Check all packet lengths and the precise shape of each answer."""

import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import solve


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is int:
        return actual == expected
    return (type(expected) is tuple and len(actual) == len(expected)
            and all(exact(x, y) for x, y in zip(actual, expected)))


def check(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    actual = solve(jobs)
    assert exact(actual, expected)


def main(filename):
    spec = importlib.util.spec_from_file_location("ski_jobs", filename)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    kinds = set()
    for count in range(1, 129):
        seed = count * 103 - 971
        packet = app.generate(seed, count)
        assert len(packet) == count
        check(app, packet)
        assert packet == app.generate(seed, count)
        kinds.update(kind for kind, _, _ in packet)
    assert kinds == {"sum", "ranges", "step", "walk"}

    # Opposite directions, multiple laps, exact wraps and disjoint circuits.
    ring = (2, 0, 3, 1, 5, 4)
    durations = (108, 117, 211, 158, 102, 138)
    queries = ((3, 0), (3, 4), (2, 199), (1, 1), (5, 3), (4, 200), (0, 2))
    walk = ("walk", "", (ring, durations, queries))
    snow = ("sum", app.SNOW, {
        "trails": ((20, 140, 3, 0), (90, 160, 7, 140), (20, 150, 4, 88)),
        "storms": ((5, 40, 0, 0), (20, 0, 1, 2), (85, 12, 4, 1),
                   (90, 4, 8, 5), (150, 20, 10, 0)),
    })
    wedges = tuple(("ranges", app.WEDGE, dict(n=n, setup=15, haul=3, side=1, climb=7))
                   for n in (0, 1, 2, 18))
    check(app, (walk, snow) + wedges + (snow, walk))
    for start in range(len(ring)):
        for ticks in (0, 1, 2, 3, 4, 5, 7, 8, 199, 200):
            check(app, (("walk", "", (ring, durations, ((start, ticks),))),))
    for limit in (min, max):
        step = app._lanes(limit)
        initial, cycle, _ = step[2]
        for ticks in (0, 1, 2, 3, 4, 5, 119, 120):
            check(app, (("step", "", (initial, cycle, ticks)),))
    print("Passed all batch lengths and focused boundary cases.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path.")
    main(sys.argv[1])
