"""Compare the district specialist with a specified reference workload."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, e in zip(actual, expected):
            exact(a, e)
    else:
        assert actual == expected, (actual, expected)


def verify(app, jobs):
    reference = tuple(app.direct(*job) for job in jobs)
    result = solve(jobs)
    exact(result, reference)
    return result


def hand_examples(app):
    bill = {
        "prices": ((10, 100, 10, 25), (11, 120, 15, 30)),
        "visits": ((10, 2, 9, 1), (11, 1, 2, 2), (10, 1, 5, 1)),
    }
    timing = dict(n=2, storage=6, courier=900, callout=100)
    day1 = ((0, 0, 0, 80), (1, 0, 0, -40), (0, 1, 1, -19))
    day2 = ((0, 0, 0, 88), (1, 0, 0, -36), (0, 1, 1, -16))
    queue = ((90, 44, 0), (day1, day2), 3)
    queries = ((0, 3), (2, 0), (1, 5), (2, 200), (0, 3))
    route = ((2, 2, 1), (333, 205, 214), queries)
    jobs = (
        ("walk", "", route),
        ("sum", app.INVOICE, bill),
        ("ranges", app.WINDOWS, timing),
        ("step", "", queue),
    )
    # Two returning stops cost 419 seconds per lap. The first two
    # daily states are (80, 50, 25) and (88, 44, 59).
    expected = (
        ((2, 752), (2, 0), (2, 1043), (2, 41900), (2, 752)),
        315 + 210 + 175,
        4 * 100 + 2 * 6 + 900,
        (80, 48, 84),
    )
    exact(verify(app, jobs), expected)
    exact(solve(jobs[::-1]), expected[::-1])
    for n in range(19):
        verify(app, (("ranges", app.WINDOWS, dict(timing, n=n)),))


def boundaries(app, batches):
    # Reuse only the first example of each shape for the boundary tests.
    pipelines = {}
    routes = {}
    for jobs in batches:
        for kind, _, data in jobs:
            if kind == "step":
                state, schedule, _ = data
                pipelines.setdefault((len(state) - 1, len(schedule)), (state, schedule))
            elif kind == "walk":
                nxt, cost, _ = data
                routes.setdefault(len(nxt), (nxt, cost))
    assert len(pipelines) == 16 and len(routes) == 17
    for (ages, period), (state, schedule) in pipelines.items():
        ticks = (0, 1, ages - 1, ages, ages + 1, ages + period, 119, 120)
        jobs = tuple(("step", "", (state, schedule, t)) for t in ticks)
        results = verify(app, jobs)
        for t, result in zip(ticks, results):
            balance = sum(state)
            for day in range(t):
                balance += sum(row[-1] for row in schedule[day % period])
            assert sum(result) == balance and min(result) >= 0
        # The waiting bins repeat every period once all the original
        # cohorts have reached the returns counter.
        assert results[3][:-1] == results[5][:-1]
        net = sum(row[-1] for day in schedule for row in day)
        assert results[5][-1] - results[3][-1] == net
        exact(results[0], state)
    for size, (nxt, cost) in routes.items():
        stop = 0
        order = []
        for _ in range(size):
            order.append(stop)
            stop = nxt[stop]
        assert sorted(order) == list(range(size))
        for resume in range(1 + size // 3):
            following = list(nxt)
            following[order[-1]] = order[resume]
            start = order[resume]
            length = size - resume
            queries = ((0, size), (start, 0), (start, length), (start, 2 * length),
                       (order[-1], 1), (order[-1], 200), (0, size - 1))
            data = tuple(following), cost, queries
            result, = verify(app, (("walk", "", data),))
            lap = sum(cost[x] for x in order[resume:])
            assert result[:5] == ((start, sum(cost)), (start, 0), (start, lap),
                                  (start, 2 * lap), (start, cost[order[-1]]))


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload.py as the only argument")
    spec = importlib.util.spec_from_file_location("district_workload", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    hand_examples(app)
    cases = [(0, 0)]
    cases.extend((i - 64, 1 + i % 13) for i in range(128))
    cases.extend((seed, 128) for seed in (0, 37, -141, 2**89 + 15))
    batches = []
    for seed, count in cases:
        jobs = app.generate(seed, count)
        assert len(jobs) == count
        result = verify(app, jobs)
        assert jobs == app.generate(seed, count)
        split = count // 2
        exact(solve(jobs[:split]) + solve(jobs[split:]), result)
        batches.append(jobs)
    boundaries(app, batches)
    print("Verified", len(cases), "generated batches and independent checks")


if __name__ == "__main__":
    main()
