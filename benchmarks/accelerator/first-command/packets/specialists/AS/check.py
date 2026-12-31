"""Differential and algebraic checks for the dispatch specialist."""

import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert type(expected) is int and actual == expected


def compare(jobs, direct):
    before = deepcopy(jobs)
    expected = tuple(direct(*job) for job in jobs)
    actual = solve(jobs)
    same(actual, expected)
    assert jobs == before
    return actual


def check_generated(app):
    for i in range(160):
        count = 1 + i % 17
        seed = (104729 * i + 41) * (-1 if i % 2 else 1)
        jobs = app.generate(seed, count)
        answers = compare(jobs, app.direct)
        same(solve(jobs[::-1]), answers[::-1])
    compare(app.generate(0, 0), app.direct)
    for seed in (0, 1, -1, 193, 2**200 + 7, -(2**257)):
        jobs = app.generate(seed, 128)
        answers = compare(jobs, app.direct)
        same(solve(jobs[:31]) + solve(jobs[31:]), answers)


def check_packing(app):
    packs = ((1250, 24, 60, 500), (1251, 8, 450, 950), (1252, 4, 850, 600))
    orders = ((1252, 2, 1, 20), (1250, 1, 0, 4))
    repeated = ((1250, 1, 0, 4), (1250, 2, 23, 24))
    jobs = tuple(("sum", app.MASS, {"orders": lines, "packs": rows})
                 for lines, rows in ((orders, packs), (orders[::-1], packs),
                                     (repeated, packs[:1]), (repeated, packs)))
    # Two trays and one loose piece weigh 8870 grams with their packaging.
    # The other line adds 1944 grams. Unused products do not affect the load.
    same(compare(jobs, app.direct), (10814, 10814, 7228, 7228))


def check_plan(app):
    jobs = []
    expected = []
    for n in range(1, 19):
        for trays in (1, 5):
            for drift in (-12, 0, 22):
                data = {"n": n, "trays": trays, "drive": 300, "drift": drift}
                jobs.append(("ranges", app.TRAY_TIME, data))
                # Charge the whole remaining load for each leg, then unload.
                aboard = sum(range(trays, trays + n))
                elapsed = 0
                for stop in range(n):
                    elapsed += aboard * (300 + stop * drift)
                    aboard -= trays + stop
                assert aboard == 0
                expected.append(elapsed)
    same(compare(tuple(jobs), app.direct), tuple(expected))


def check_stock(app):
    for depth in range(1, 5):
        outstanding = (9, 11, 10, 8)[:depth]
        pool = (depth + 1) * 12 + 6
        state = (pool - sum(outstanding), *outstanding)
        d = len(state)
        shift = tuple(tuple(int(j == i) for j in range(d + 1))
                      for i in range(1, d - 1))
        for period in range(1, 5):
            issues = (10, 8, 12, 9)[:period]
            schedule = tuple(((1,) + (0,) * (d - 2) + (1, -q),
                              (0,) * d + (q,), *shift) for q in issues)
            days = (*range(12), 119, 120)
            jobs = tuple(("step", "", (state, schedule, t)) for t in days)
            results = compare(jobs, app.direct)
            assert results[0] == state
            for i, t in enumerate(days):
                current = results[i]
                assert sum(current) == pool and min(current) >= 0
                if depth <= t < 12 - period:
                    assert current == results[i + period]
                if i and t == days[i - 1] + 1:
                    old = results[i - 1]
                    q = issues[(t - 1) % period]
                    assert current == (old[0] + old[-1] - q, q, *old[1:-1])


def check_routes(app):
    # Depot, sites 2, 1 and 3, then back to the depot. Each bay enters once.
    nxt = (2, 3, 1, 0, 1, 3, 0)
    cost = (10, -50, 22, 8, -40, 80, 1)
    taps = ((4, 0), (4, 1), (4, 2), (4, 5), (0, 200), (4, 1))
    jobs = (("walk", "", (nxt, cost, taps)),)
    expected = ((4, 0), (1, -40), (3, -90), (1, -50), (0, -500), (1, -40))
    same(compare(jobs, app.direct), (expected,))
    for length in (0, 1, 2, 3, 4, 5, 14, 15, 196):
        queries = tuple((site, length) for site in range(7))
        later = tuple((site, length + 4) for site in range(7))
        jobs = tuple(("walk", "", (nxt, cost, q))
                     for q in (queries, later, *((query,) for query in queries)))
        first, second, *singles = compare(jobs, app.direct)
        assert tuple(item[0] for item in singles) == first
        for site, (end, total) in enumerate(first):
            if length or site < 4:
                assert second[site] == (end, total - 10)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Expected the path to workload.py")
    path = Path(sys.argv[1]).resolve(strict=True)
    if path.name != "workload.py":
        raise SystemExit("Expected workload.py")
    sys.path.insert(0, str(path.parent))
    import workload

    assert Path(workload.__file__).resolve() == path
    check_generated(workload)
    check_packing(workload)
    check_plan(workload)
    check_stock(workload)
    check_routes(workload)


if __name__ == "__main__":
    main()
