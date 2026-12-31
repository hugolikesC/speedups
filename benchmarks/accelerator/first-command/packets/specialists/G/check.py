"""Check mixed reports, accounting identities and press cycle boundaries."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def exact(got, want):
    assert type(got) is type(want), (got, want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for a, b in zip(got, want):
            exact(a, b)
    else:
        assert got == want, (got, want)


def compare(app, jobs):
    saved = deepcopy(jobs)
    expected = tuple(app.direct(*job) for job in jobs)
    got = solve(jobs)
    exact(got, expected)
    assert jobs == saved
    return got


def account_cases(app):
    for length in range(1, 5):
        demand = (4, 19, 8, 16)[:length]
        opening = (120, demand[0], 3_000, -1_500)
        schedule = []
        for i, units in enumerate(demand):
            incoming = (0, 22, 8, 14)[i]
            delta = demand[(i + 1) % length] - units
            schedule.append(((1, -1, 0, 0, incoming),
                             (0, 1, 0, 0, delta),
                             (0, 600, 0, 0, 0),
                             (0, -25 * (i + 1), 1, 1, -200 * incoming)))
        schedule = tuple(schedule)
        # Independent simultaneous matrix updates for every possible horizon.
        state = opening
        for ticks in range(121):
            job = ("step", "", (opening, schedule, ticks))
            exact(solve((job,)), (state,))
            if ticks in (0, 1, length, length + 1, 119, 120):
                compare(app, (job,))
            if ticks < 120:
                vector = state + (1,)
                state = tuple(sum(a * b for a, b in zip(row, vector))
                              for row in schedule[ticks % length])


def edge_cases(app):
    # Loss on a bulk order, first and last codes, repeated parcels.
    tables = {"books": ((1000, 569, 170, 100), (1001, 180, 45, 20)),
              "orders": ((1000, 24, 650, 780), (1001, 1, 1100, 205),
                         (1000, 24, 650, 780))}
    margin = ("sum", app.SUM_SOURCE, tables)
    for n in (0, 1, 2, 17, 18):
        data = {"n": n, "initial": 180, "growth": 10, "sales": 10, "storage": 7}
        job = ("ranges", app.RANGE_SOURCE, data)
        exact(compare(app, (margin, job)), (-5382, 1260 * n * (n + 1) // 2))

    # Positive, negative and zero net delay, with and without one-off proofs.
    for proofs in ((), (5,), (3, 8, 2, 7)):
        for loop in ((5, -4, -1), (-5, -4, -5), (12, 4, 4, 3, 1, 0, 6) * 5):
            cost = proofs + loop
            start, end = len(proofs), len(cost)
            nxt = tuple(range(1, end)) + (start,)
            queries = ((0, 0), (0, end), (start, len(loop)), (end - 1, 1),
                       (0, end - 1), (0, end + 1), (0, 200), (end - 1, 200),
                       (0, 200), (start, 5), (start, 5 + len(loop)))
            job = ("walk", "", (nxt, cost, queries))
            answers, = compare(app, (job,))
            exact(answers[:4], ((0, 0), (start, sum(cost)), (start, sum(loop)),
                                (start, cost[-1])))
            exact(answers[-1], (answers[-2][0], answers[-2][1] + sum(loop)))
            exact(answers[6], answers[8])


def main(path):
    spec = spec_from_file_location("press", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    compare(app, app.generate(0, 0))
    for i in range(168):
        compare(app, app.generate(31 * i - 2029, 1 + i % 12))
    for seed in (-1, 0, 101, 10**25 + 39):
        jobs = app.generate(seed, 128)
        saved = compare(app, jobs)
        exact(solve(jobs[::-1]), saved[::-1])
        exact(saved, solve(jobs[:65]) + solve(jobs[65:]))
    account_cases(app)
    edge_cases(app)
    print("Mixed batches and boundary checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply workload.py as the only argument")
    main(sys.argv[1])
