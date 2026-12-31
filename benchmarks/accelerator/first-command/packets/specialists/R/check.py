"""Differential and structural checks for the four festival estimates."""

from copy import deepcopy
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert type(actual) is int and actual == expected, (actual, expected)


def compare(workload, jobs):
    original = deepcopy(jobs)
    expected = tuple(workload.direct(*job) for job in jobs)
    result = solve(jobs)
    exact(result, expected)
    assert jobs == original
    exact(solve(jobs[::-1]), expected[::-1])
    return result


def check_materials(workload):
    plots = ((1, 3, 4, 12), (0, 4, 5, 15), (1, 3, 4, 12))
    data = {"quotes": ((0, 100, 30, 400), (1, 150, 40, 500)), "plots": plots}
    rates = ("sum", workload.PLOTS, data)
    cables = tuple(("ranges", workload.LEADS, {"n": n, "lead": 20, "depth": 47, "frontage": 33})
                   for n in range(19))
    answer = compare(workload, (rates,) + cables + (rates,))
    assert answer[0] == answer[-1] == 2 * 2780 + 2850
    totals = answer[1:-1]
    assert totals[0] == 0 and totals[1] == 20 and totals[3] == 628
    for i in range(18):
        # One new row contains i+1 leads, separated by a fixed frontage.
        assert totals[i+1] - totals[i] == (i+1)*(20 + 47*i) + 33*i*(i+1)//2


def check_rope(workload):
    initial = (-30, 22, 37, 0)

    def move(sign, turn):
        return ((1, 0, sign, 0, 0), (0, 1, 0, 0, 46*turn),
                (0, 0, 1, 0, 37*turn), (0, 0, abs(sign), 1, 46*turn))

    for direction in (-1, 1):
        for mask in range(4):
            actions = []
            for i, sign in enumerate((direction, -direction)):
                if mask & (1 << i):
                    actions.extend((move(sign, 0), move(0, 1)))
                else:
                    actions.append(move(sign, 1))
            schedule = tuple(actions)
            jobs = tuple(("step", "", (initial, schedule, ticks))
                         for ticks in range(9 * len(schedule) + 1))
            positions = compare(workload, jobs)
            for period in range(10):
                x, y, width, used = positions[period * len(schedule)]
                assert (x, y, width) == (-30 - direction*37*period, 22 + 92*period, 37 + 74*period)
                assert used == 92*period + 37*period*(2*period+1)


def check_carts(workload):
    # Entrances 3 and 5 share node 4, and 6 joins via 5. The loop is 0,1,2.
    nxt = (1, 2, 0, 4, 0, 4, 5)
    costs = (12, 27, 32, 17, 29, 18, 26)
    queries = ((3, 0), (3, 1), (3, 2), (3, 5), (0, 2), (0, 3), (0, 4), (2, 1),
               (6, 0), (6, 1), (6, 2), (6, 3), (6, 4), (6, 6), (5, 200), (0, 199))
    job = ("walk", "", (nxt, costs, queries))
    singles = tuple(("walk", "", (nxt, costs, (q,))) for q in queries)
    together, *parts = compare(workload, (job,) + singles)
    assert together == tuple(part[0] for part in parts)
    assert together[:4] == ((3, 0), (4, 17), (0, 46), (0, 117))
    assert together[11] == (0, 73) and together[13] == (0, 144)


def run(path):
    spec = importlib.util.spec_from_file_location("festival_application", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    for seed in range(160):
        compare(workload, workload.generate(seed, 1 + seed % 15))
    for seed in (7, 21, 184, 8191):
        compare(workload, workload.generate(seed, 128))
    exact(solve(()), ())
    check_materials(workload)
    check_rope(workload)
    check_carts(workload)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the workload file as the only argument.")
    run(sys.argv[1])
    print("Checks passed.")
