"""Compare every answer with a direct ferry calculation."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def match(result, expected):
    assert type(result) is type(expected)
    if type(expected) is tuple:
        assert len(result) == len(expected)
        for item, reference in zip(result, expected):
            match(item, reference)
    else:
        assert type(expected) is int and result == expected


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    path = Path(sys.argv[1]).resolve(strict=True)
    assert path.name == "workload.py"
    sys.path.insert(0, str(path.parent))
    import workload
    assert Path(workload.__file__).resolve() == path

    def check(jobs):
        expected = tuple(workload.direct(*job) for job in jobs)
        match(solve(jobs), expected)

    layouts = {}
    for count in range(1, 129):
        jobs = workload.generate(127 * count - 701, count)
        check(jobs)
        for kind, _, data in jobs:
            if kind == "step":
                state, schedule, _ = data
                layouts[len(state) - 2, len(schedule)] = state, schedule

    assert len(layouts) == 12
    for state, schedule in layouts.values():
        check(tuple(("step", "", (state, schedule, t))
                    for t in (0, 1, 2, 3, 4, 5, 119, 120)))
    print("OK  128 generated batches and 96 boarding boundary cases")


if __name__ == "__main__":
    main()
