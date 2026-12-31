"""Check exact answers, job order, independence and boundary behavior."""

from copy import deepcopy
import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            compare(a, b)
    else:
        assert type(actual) is int and actual == expected


def verify(workload, jobs):
    saved = deepcopy(jobs)
    expected = tuple(workload.direct(*job) for job in jobs)
    results = solve(jobs)
    compare(results, expected)
    compare(solve(jobs[::-1]), expected[::-1])
    assert jobs == saved
    for (kind, _, data), answer in zip(jobs, results):
        if kind == "step":
            assert sum(answer) == sum(data[0])
    return results


def edge_cases(workload, sources):
    bands = ((300, 65, 25, 8), (301, 110, 50, 9))
    order = (301, 2, 4, 1)
    second = (300, 1, 6, 2)
    jobs = tuple(("sum", sources["sum"], {"bands": bands, "orders": orders})
                 for orders in ((order,), (second,), (order, second, order)))
    small, other, combined = verify(workload, jobs)
    assert small == 9 * 329 and other == 8 * 188 and combined == 2 * small + other

    for n in (0, 1, 2, 18):
        spec = {"n": n, "pitch": 120, "seam": 12, "copies": 3}
        result, = verify(workload, (("ranges", sources["ranges"], spec),))
        # Doubling the unordered choices counts each diagonal twice.
        square = sum(3 * (240 * (u + v) + 12)
                     for u in range(1, n + 1) for v in range(1, n + 1))
        diagonal = sum(3 * (480 * u + 12) for u in range(1, n + 1))
        assert 2 * result == square + diagonal

    nxt = (1, 2, 3, 4, 2, 6, 5)
    lengths = (25, 32, 188, 329, 188, 329, 188)
    queries = ((0, 0), (0, 1), (0, 2), (0, 4), (0, 5), (2, 3), (4, 1),
               (4, 3), (0, 8), (5, 2), (6, 2), (6, 200), (4, 0), (0, 5))
    route, = verify(workload, (("walk", "", (nxt, lengths, queries)),))
    assert route[4] == route[-1] == (2, 762)
    assert route[8] == (2, 762 + 705)
    assert route[11] == (6, 51700)

    for leader in range(3):
        for size in range(2, 9):
            end = leader + size
            nxt = tuple(range(1, end)) + (leader,)
            lengths = (25, 120)[:leader] + ((188, 329) * 4)[:size]
            for start in range(end):
                first_wrap = end - start
                steps = (0, first_wrap - 1, first_wrap, first_wrap + 1, first_wrap + size, 200)
                queries = tuple((start, steps_taken) for steps_taken in steps)
                answers, = verify(workload, (("walk", "", (nxt, lengths, queries)),))
                assert answers[2] == (leader, sum(lengths[start:]))
                assert answers[4] == (leader, answers[2][1] + sum(lengths[leader:]))


def check(workload):
    lines = {}
    sources = {}
    for seed in range(-5, 11):
        for count in (0, 1, 2, 3, 4, 5, 7, 8, 9, 13):
            verify(workload, workload.generate(seed, count))
    for seed in (0, 7, 19, 92):
        jobs = workload.generate(seed, 128)
        verify(workload, jobs)
        for kind, source, data in jobs:
            sources[kind] = source
            if kind == "step":
                state, schedule, _ = data
                lines[len(state), len(schedule)] = state, schedule

    assert set(lines) == {(d, size) for d in (3, 4, 5) for size in (1, 2, 3, 4)}
    for (_, size), (state, schedule) in lines.items():
        ticks = (0, 1, 2, 3, 4, size - 1, size, size + 1, 119, 120)
        batch = tuple(("step", "", (state, schedule, t)) for t in ticks)
        answers = verify(workload, batch)
        assert answers[0] == state
        assert answers[1][2:-1] == state[1:-2]
        assert answers[1][-1] == state[-1] + state[-2]
    edge_cases(workload, sources)


if __name__ == "__main__":
    filename, = sys.argv[1:]
    spec = importlib.util.spec_from_file_location("workload", filename)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
