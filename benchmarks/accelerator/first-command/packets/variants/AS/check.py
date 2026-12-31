"""Check generated prefixes and the boundaries of both dispatch shortcuts."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def _same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for value, reference in zip(actual, expected):
            _same(value, reference)
    else:
        assert type(actual) is int and actual == expected


def main():
    assert len(sys.argv) == 2
    path = Path(sys.argv[1]).resolve()
    assert path.name == "workload.py"
    sys.path.insert(0, str(path.parent))
    import workload
    assert Path(workload.__file__).resolve() == path

    shapes = {}
    for seed in (0, 1, 2, 7, 19, 41, 132, 31415):
        jobs = workload.generate(seed, 128)
        expected = tuple(workload.direct(*job) for job in jobs)
        # The generator defines shorter batches as prefixes of this sheet stream.
        for count in range(1, 129):
            _same(solve(jobs[:count]), expected[:count])
        for kind, _, data in jobs:
            if kind == "step":
                state, schedule, _ = data
                shapes[len(state), len(schedule)] = state, schedule

    assert len(shapes) == 16
    for state, schedule in shapes.values():
        jobs = tuple(("step", "", (state, schedule, t)) for t in (*range(10), 120))
        _same(solve(jobs), tuple(workload.direct(*job) for job in jobs))

    edge, cost = (2, 0, 1, 2, 0), (4, -11, 2, 0, -7)
    # Start from a bay, straddle the direct-walk cutoff and cross full laps.
    for hops in (0, 1, 2, 3, 4, 5, 6, 7, 199, 200):
        queries = ((4, hops), (3, 0), (1, 200), (4, hops), (0, 2), (2, 6))
        jobs = tuple(("walk", "", (edge, cost, queries[:k])) for k in range(1, 7))
        _same(solve(jobs), tuple(workload.direct(*job) for job in jobs))


if __name__ == "__main__":
    main()
