"""Compare generated lots and exercise the packing and label boundaries."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fast import solve


def same(result, expected):
    assert type(result) is type(expected)
    if type(result) is tuple:
        assert len(result) == len(expected)
        for x, y in zip(result, expected):
            same(x, y)
    else:
        assert type(result) is int and result == expected


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload.py path")
    path = Path(sys.argv[1]).resolve()
    assert path.name == "workload.py"
    sys.path.insert(0, str(path.parent))
    import workload
    assert Path(workload.__file__).resolve() == path

    lines = {}
    drums = {}
    for count in range(129):
        jobs = workload.generate(137 * count - 3581, count)
        expected = tuple(workload.direct(*job) for job in jobs)
        same(solve(jobs), expected)
        for kind, _, data in jobs:
            if kind == "step":
                state, schedule, ticks = data
                if ticks >= 10:
                    lines.setdefault((len(state), len(schedule)), (state, schedule))
            elif kind == "walk":
                nxt, costs, queries = data
                if any(steps >= 100 for _, steps in queries):
                    drums.setdefault(nxt[-1], (nxt, costs))

    assert len(lines) == 16 and set(drums) == set(range(5))
    for state, schedule in lines.values():
        jobs = tuple(("step", "", (state, schedule, t)) for t in range(11))
        answers = solve(jobs)
        same(answers, tuple(workload.direct(*job) for job in jobs))
        assert all(sum(answer) == sum(state) for answer in answers)
    for head, (nxt, costs) in drums.items():
        n = len(nxt)
        queries = tuple((pos, t) for pos in (0, head, n - 1)
                        for t in (0, n - pos - 1, n - pos, n - pos + 1, 2 * n - head - pos))
        job = ("walk", "", (nxt, costs, queries))
        same(solve((job,)), (workload.direct(*job),))


if __name__ == "__main__":
    main()
