"""Compare independently generated batches of every supported length."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert type(expected) is int and actual == expected


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Expected a path to workload.py")
    path = Path(sys.argv[1]).resolve(strict=True)
    if path.name != "workload.py":
        raise SystemExit("Expected workload.py")
    sys.path.insert(0, str(path.parent))
    import workload

    assert Path(workload.__file__).resolve() == path
    for count in range(129):
        seed = (count * 65537 + 51) * (-1 if count % 2 else 1)
        jobs = workload.generate(seed, count)
        expected = tuple(workload.direct(*job) for job in jobs)
        same(solve(jobs), expected)
        same(solve(jobs[::-1]), expected[::-1])

    # Check surviving ready slots while the initial fleet is still rotating.
    for kind, source, data in workload.generate(0, 128):
        if kind == "step":
            state, phases, _ = data
            jobs = tuple((kind, source, (state, phases, runs))
                         for runs in (0, 1, 2, 3, 4, 5, 119, 120))
            same(solve(jobs), tuple(workload.direct(*job) for job in jobs))


if __name__ == "__main__":
    main()
