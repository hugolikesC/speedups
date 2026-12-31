"""Check batches and signed cart cycles against the supplied direct loops."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def exact(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            exact(a, b)
    else:
        assert got == expected, (got, expected)


def check(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    exact(solve(jobs), expected)


def main(path):
    spec = spec_from_file_location("props", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for count in range(129):
        jobs = app.generate(1907 * count - 3101, count)
        assert len(jobs) == count
        check(app, jobs)

    # Five stations. Mix fixed points, transpositions and longer cycles.
    state = (-4, 12, 1, -1, 0)
    routes = ((1, 0, 3, 4, 2), (4, 0, 1, 2, 3), (4, 3, 2, 1, 0), (0, 1, 2, 3, 4))
    offsets = (-4, -3, -1, 4, 2)
    schedule = tuple(tuple(tuple(int(col == source) for col in range(5)) + (delta,)
                           for source, delta in zip(route, offsets)) for route in routes)
    for period in range(1, 5):
        jobs = tuple(("step", "", (state, schedule[:period], ticks))
                     for ticks in range(121))
        check(app, jobs)

    nxt = (2, 2, 4, 4, 5, 3)
    cost = (5, 3, -6, 7, -8, 1)
    queries = ((1, 0), (0, 1), (0, 2), (2, 3), (3, 200), (5, 7), (0, 200))
    check(app, (("walk", "", (nxt, cost, queries)),))
    print("All batch sizes and boundary cases passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload.py as the only argument")
    main(sys.argv[1])
