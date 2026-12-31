"""Check generated packets and routes with a partially unseen approach."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def compare(actual, wanted):
    assert type(actual) is type(wanted)
    if isinstance(wanted, tuple):
        assert len(actual) == len(wanted)
        for got, expected in zip(actual, wanted):
            compare(got, expected)
    else:
        assert actual == wanted


def check(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    compare(solve(jobs), expected)


def main(path):
    spec = spec_from_file_location("workshop", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    for count in range(129):
        seed = (count + 1) * (7919 if count % 2 else -8539)
        check(app, app.generate(seed, count))

    # Include multiple laps before the path is full, zero steps from a
    # missing stop, and queries ending before the recorded part of the path.
    for approach in range(5):
        n = approach + 2
        nxt = tuple(range(1, n)) + (approach,)
        costs = (2,) * approach + (5, 24)
        for first in range(n):
            for start in range(n):
                queries = ((first, 1),) + tuple((start, t) for t in (*range(12), 200))
                check(app, (("walk", "", (nxt, costs, queries)),))

    # Check every queue length on a single recurring day, including a
    # partial fill and the transition to the constant occupancy shortcut.
    for stages in range(1, 4):
        state = (50,) + tuple(range(1, stages + 1)) + (0,)
        d = len(state)
        rows = [(1,) + (0,) * (stages - 1) + (1, 0, -7), (0,) * d + (7,)]
        for i in range(1, stages):
            rows.append(tuple(int(j == i) for j in range(d + 1)))
        rows.append((0,) * stages + (234, 1, 125))
        check(app, tuple(("step", "", (state, (tuple(rows),), t))
                         for t in (0, 1, 2, 3, 4, 120)))
    print("All checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the path to workload.py")
    main(sys.argv[1])
