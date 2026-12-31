"""Differential checks and hand-worked shipment examples."""

from copy import deepcopy
import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def exact(result, expected):
    if type(expected) is int:
        assert type(result) is int and result == expected, (result, expected)
        return
    assert type(expected) is tuple and type(result) is tuple and len(result) == len(expected)
    for actual, wanted in zip(result, expected):
        exact(actual, wanted)


def compare(workload, jobs):
    original = deepcopy(jobs)
    answers = solve(jobs)
    assert jobs == original
    exact(answers, tuple(workload.direct(*job) for job in jobs))
    for (kind, _, data), answer in zip(jobs, answers):
        if kind == "step":
            start, plan, ticks = data
            assert sum(start) == sum(answer) and min(answer) >= 0
            assert answer[0] == start[0] + sum(plan[i % len(plan)][0][-1] for i in range(ticks))
        elif kind == "walk":
            _, costs, queries = data
            assert answer[0] == (0, sum(costs[:queries[0][1]]))
    return answers


def examples(workload):
    # Two cuts for the first family total three strips in each direction
    # plus ten centimetres. The three lots contribute 680, 140 and 1092.
    packing = {"lots": ((0, 2, 80, 30), (1, 1, 55, 25), (0, 3, 90, 28)),
               "pads": ((0, 2, 1, 4), (0, 1, 2, 6), (1, 1, 3, 10))}
    travel = {"n": 3, "dock": 300, "rowgap": 100, "baygap": 70}
    first = ((1, 0, 0, 0, -2), (0, 0, 0, 0, 2),
             (0, 1, 1, 0, 0), (0, 0, 0, 1, 0))
    second = ((1, 0, 0, 0, -1), (0, 1, 0, 0, 1),
              (0, 0, 0, 0, 0), (0, 0, 1, 1, 0))
    initial = (3, 1, 1, 1)
    route = ((1, 2, 3, 0, 1, 4), (20, 8, 11, 21, 9, 12),
             ((0, 4), (5, 0), (5, 1), (5, 2), (5, 4), (5, 10), (5, 1), (1, 200)))
    jobs = (
        ("walk", "", route),
        ("step", "", (initial, (first, second), 1)),
        ("ranges", workload.TRAVEL, travel),
        ("sum", workload.PACKING, packing),
    )
    exact(compare(workload, jobs), (
        ((0, 60), (5, 0), (4, 12), (1, 21), (3, 40), (1, 141), (4, 12), (1, 3000)),
        (1, 2, 2, 1), 5760, 1912,
    ))

    # Each gate opens only once in four steps, simultaneously. A case
    # entering the first gate cannot also leave it during that step.
    release = ((1, 0, 0, 0, 0, -1), (0, 0, 0, 0, 0, 1),
               (0, 1, 0, 0, 0, 0), (0, 0, 1, 0, 0, 0), (0, 0, 0, 1, 1, 0))
    hold = tuple(tuple(int(i == j) for j in range(6)) for i in range(5))
    for ticks in (0, 1, 2, 4, 5, 11, 12, 13, 119, 120):
        data = ((30, 1, 1, 2, 2), (release, hold, hold, hold), ticks)
        result, = compare(workload, (("step", "", data),))
        if ticks == 120:
            exact(result, (0, 1, 1, 1, 33))

    direct_route = ((1, 0), (20, 12), ((0, 2),))
    truck_to_stage = ((1, 0), (((1, 0, -1), (0, 1, 1)),), 1)
    exact(compare(workload, (
        ("step", "", truck_to_stage),
        ("walk", "", direct_route),
        ("ranges", workload.TRAVEL, dict(travel, n=1)),
    )), ((0, 1), ((0, 32),), 600))


def main(workload):
    examples(workload)
    for i in range(160):
        seed = (i * 16381 - 8309) * (-1 if i % 2 else 1)
        jobs = workload.generate(seed, i % 17)
        answers = compare(workload, jobs)
        cut = len(jobs) // 2
        exact(solve(jobs[:cut]) + solve(jobs[cut:]), answers)
    for seed in (0, 41, -6057, 2**70 + 9):
        jobs = workload.generate(seed, 128)
        answers = compare(workload, jobs)
        exact(solve(jobs[::-1]), answers[::-1])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the assigned workload.py")
    spec = importlib.util.spec_from_file_location("application", sys.argv[1])
    application = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(application)
    main(application)
    print("OK")
