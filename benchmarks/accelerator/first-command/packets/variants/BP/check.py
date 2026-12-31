"""Check generated batches and rotation boundaries against direct execution."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def exact(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for left, right in zip(got, want):
            exact(left, right)
    else:
        assert got == want, (got, want)


def compare(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    exact(solve(jobs), expected)


def rotations(app):
    for size in range(2, 6):
        state = tuple(100 * i for i in range(size))
        for length in range(1, 5):
            for moves in product((0, 1), repeat=length - 1):
                schedule = []
                for phase, move in enumerate(moves + (1,)):
                    rows = []
                    for dest in range(size):
                        src = (dest + move) % size
                        row = tuple(int(src == i) for i in range(size))
                        rows.append(row + (16 * (2 + phase) if src == 0 else 0,))
                    schedule.append(tuple(rows))
                boundary = size * length
                trials = (0, 1, boundary - 1, boundary, boundary + 1, 119, 120)
                compare(app, tuple(("step", "", (state, tuple(schedule), t)) for t in trials))


def main(app):
    for count in range(129):
        compare(app, app.generate(73 * count - 19, count))
    for seed in (0, -1, 2**70 + 157):
        jobs = app.generate(seed, 16)
        for job in jobs:
            compare(app, (job,))
        compare(app, jobs[::-1])
    rotations(app)

    # Identical payload limits on both sides of the direct scan boundary.
    for m in (6, 7):
        data = {"rigs": ((1500, 3000, 125, 2),) * 3,
                "heads": ((1500, 700, 75, 3),) * m}
        compare(app, (("sum", app.SUM_SOURCE, data),))

    for nxt in ((1, 2, 3, 0), (2, 3, 1, 1)):
        asks = tuple((i, t) for i in range(4) for t in (0, 1, 4, 200))
        compare(app, (("walk", "", (nxt, (-55, 73, -5, 10), asks)),))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload module path.")
    spec = spec_from_file_location("camera_jobs", sys.argv[1])
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    main(app)
