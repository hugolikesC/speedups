"""Differential and algebraic checks for workshop plans."""

from copy import deepcopy
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("workshop_inputs", path)
    if spec is None or spec.loader is None:
        raise ValueError("Expected a Python application module")
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is int:
        assert actual == expected
    else:
        assert type(expected) is tuple and len(actual) == len(expected)
        for a, b in zip(actual, expected):
            compare(a, b)


def verify(app, jobs):
    saved = deepcopy(jobs)
    actual = solve(jobs)
    assert jobs == saved
    compare(actual, tuple(app.direct(*job) for job in jobs))
    for (kind, _, data), result in zip(jobs, actual):
        if kind == "sum":
            # Price the models first instead of consolidating the orders.
            prices = {}
            for model, pieces, cents, _ in data["fittings"]:
                prices[model] = prices.get(model, 0) + pieces * cents
            assert result == sum(prices[model] * units for model, units, _, _ in data["orders"])
        elif kind == "ranges":
            n = data["n"]
            if n < 18:
                wider = dict(data, n=n + 1)
                extra, = solve(((kind, app.RANGES, wider),))
                column = sum(data["span"] + n * data["gain"] +
                             2 * (data["depth"] - j * data["taper"]) for j in range(n + 1))
                assert extra - result == column * data["copies"]
        elif kind == "step":
            state, period, ticks = data
            total = sum(state)
            for i in range(ticks):
                move = period[i % len(period)]
                total += move[0][-1] + move[-1][-1]
            assert total == sum(result) and min(result[:-1]) >= 0
        else:
            nxt, costs, requests = data
            start, length = requests[0]
            assert start == 0 and nxt[length - 1] == 0
            assert result[0] == (0, sum(costs[:length]))
    return actual


def examples(app):
    hardware = {
        "orders": ((0, 5, 1, 3), (1, 3, 2, 5), (0, 2, 3, 9)),
        "fittings": ((0, 2, 35, 1), (1, 12, 4, 2), (0, 4, 40, 3)),
    }
    shelves = {"n": 0, "copies": 5, "span": 300, "gain": 5, "depth": 330, "taper": 10}
    production = ((5, -2), (((0, 0, 7), (1, 1, -4)), ((1, 0, 3), (0, 1, -3))), 3)
    trolley = ((1, 2, 3, 0, 1, 4, 5, 0), (40, 11, 18, 17, 8, 6, 7, 9),
               ((0, 4), (6, 0), (6, 1), (6, 2), (6, 3), (6, 5), (1, 199), (7, 5), (6, 2)))
    jobs = (("ranges", app.RANGES, shelves), ("step", "", production),
            ("sum", app.SUM, hardware), ("walk", "", trolley))
    # Seven units at 230 cents and three at 48. A stock deficit recovers
    # after the third shift. The first two aisle moves take 7 + 6 seconds.
    compare(verify(app, jobs), (0, (7, 2), 1754,
            ((0, 86), (6, 0), (5, 7), (4, 13), (1, 21), (3, 50),
             (0, 4260), (0, 95), (4, 13))))
    verify(app, tuple(("ranges", app.RANGES, dict(shelves, n=n)) for n in range(19)))


def check_aisles(app):
    for length in (2, 19):
        ring = tuple(range(1, length)) + (0,)
        nxt = ring + tuple(range(length - 1, length + 20))
        costs = (40,) + (12,) * (length - 1) + (6,) * 21
        far = len(nxt) - 1
        lap = ((0, length),)
        trips = lap + tuple((far, t) for t in (0, 1, 20, 21, 22, 21 + length, 200))
        basic, full = verify(app, (("walk", "", (ring, costs[:length], lap)),
                                   ("walk", "", (nxt, costs, trips))))
        assert basic[0] == full[0]
        assert full[3:6] == ((length, 120), (length - 1, 126), (0, 138))
        assert full[6] == (length - 1, 126 + basic[0][1])


def make_shift(stations, mask, intake, shipments):
    destinations = tuple(j + ((mask >> j) & 1) for j in range(stations)) + (stations,)
    offsets = (intake,) + (0,) * (stations - 1) + (-shipments,)
    return tuple(tuple(int(target == row) for target in destinations) + (add,)
                 for row, add in enumerate(offsets))


def check_stations(app):
    for stations in range(1, 5):
        initial = tuple(range(1, stations + 1)) + (-3,)
        full = (1 << stations) - 1
        for masks in ((full,), (full, 0), (full, full, full),
                      (full, 0, 0, 0), (full, 5 & full, 10 & full, 0)):
            schedule = tuple(make_shift(stations, mask, i + 3, 7 - i)
                             for i, mask in enumerate(masks))
            period = len(schedule)
            boundary = stations * period
            times = (0, 1, 2, 3, boundary - 1, boundary, boundary + 1,
                     boundary + period, 119, 120)
            jobs = tuple(("step", "", (initial, schedule, t)) for t in times)
            outputs = verify(app, jobs)
            # At identical phases after the initial waiting kits clear, only
            # finished stock can change between consecutive cycles.
            assert outputs[5][:-1] == outputs[7][:-1]
            assert outputs[7][-1] - outputs[5][-1] == sum(
                matrix[0][-1] + matrix[-1][-1] for matrix in schedule)


def main(app):
    examples(app)
    check_aisles(app)
    check_stations(app)
    for trial in range(144):
        seed = (trial * 89_243 + 71) * (-1 if trial % 2 else 1)
        jobs = app.generate(seed, trial % 17)
        verify(app, jobs)
    for seed in (0, -923, 872361, 10**25 + 53):
        jobs = app.generate(seed, 128)
        verify(app, jobs)
        cut = 73
        assert solve(jobs[:cut]) + solve(jobs[cut:]) == solve(jobs)
        assert solve(jobs[::-1]) == solve(jobs)[::-1]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application module as a single argument")
    main(load_application(sys.argv[1]))
