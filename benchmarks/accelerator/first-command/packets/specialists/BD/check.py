"""Differential tests and museum-specific invariants."""

from importlib.util import module_from_spec, spec_from_file_location
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from specialist import solve


def exact(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for value, target in zip(got, want):
            exact(value, target)
    else:
        assert type(want) is int and got == want


def compare(workload, jobs):
    expected = tuple(workload.direct(*job) for job in jobs)
    actual = solve(jobs)
    exact(actual, expected)
    return actual


def examples(workload):
    shows = ((0, 2, 10, 2), (1, 1, 15, 4), (0, 3, 20, 3))
    roles = ((1, 1, 0, 0), (0, 2, 3, 1), (0, 1, 1, 0))
    tours = dict(n=3, prep=2, briefing=3, transfer=1)
    swap = ((0, 1, 0, 0), (1, 0, 0, 0), (1, 5, 1, -10))
    route = ((1, 2, 0, 1), (2, 4, 1, 5), ((3, 0), (3, 4), (1, 3), (0, 200)))
    jobs = (
        ("walk", "", route),
        ("step", "", ((2, 3, -1), (swap,), 120)),
        ("sum", workload.SHOWS, dict(shows=shows, roles=roles)),
        ("ranges", workload.TOURS, tours),
    )
    result = compare(workload, jobs)
    exact(result, (((3, 0), (1, 12), (1, 7), (2, 468)), (2, 3, 599), 343, 46))
    # The first two shifts earn seven and three minutes respectively.
    counters = tuple(("step", "", ((2, 3, -1), (swap,), t)) for t in range(4))
    exact(compare(workload, counters), ((2, 3, -1), (3, 2, 6), (2, 3, 9), (3, 2, 16)))


def properties(jobs, answers):
    for (kind, source, data), answer in zip(jobs, answers):
        if kind == "step":
            state, schedule, _ = data
            assert sum(answer[:-1]) == sum(state[:-1])
            # One complete schedule per post always restores all teams.
            ticks = (len(state) - 1) * len(schedule)
            first, second = solve(tuple((kind, source, (state, schedule, length))
                                        for length in (ticks, 2*ticks)))
            assert first[:-1] == second[:-1] == state[:-1]
            assert second[-1] - first[-1] == first[-1] - state[-1]
        elif kind == "walk":
            nxt, costs, requests = data
            reverse = (kind, source, (nxt, costs, requests[::-1]))
            exact(solve((reverse,)), (answer[::-1],))
        elif kind == "sum":
            reversed_roles = dict(data, roles=data["roles"][::-1])
            assert solve(((kind, source, reversed_roles),)) == (answer,)
        else:
            n = data["n"]
            by_length = sum((n + 1 - stops) * (data["prep"] + data["briefing"]*stops
                                               + data["transfer"]*(stops - 1))
                            for stops in range(1, n + 1))
            assert by_length == answer


def main(path):
    spec = spec_from_file_location("museum_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    examples(workload)
    compare(workload, ())
    for seed in range(-6, 6):
        for count in range(1, 12):
            jobs = workload.generate(71*seed + count, count)
            answers = compare(workload, jobs)
            exact(solve(jobs[::-1]), answers[::-1])
    for seed in (-39, 0, 12345):
        jobs = workload.generate(seed, 128)
        answers = compare(workload, jobs)
        properties(jobs, answers)
        exact(solve(jobs[:51]) + solve(jobs[51:]), answers)
        assert jobs == workload.generate(seed, 128)
    print("All checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload.py path")
    main(sys.argv[1])
