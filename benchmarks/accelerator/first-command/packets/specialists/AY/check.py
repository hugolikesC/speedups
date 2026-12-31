"""Small deterministic checks for independent workshop requests."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(filename):
    spec = spec_from_file_location("park_application", filename)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def exact(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for x, y in zip(got, want):
            exact(x, y)
    else:
        assert type(want) is int and got == want, (got, want)


def compare(app, jobs):
    original = deepcopy(jobs)
    expected = tuple(app.direct(*job) for job in jobs)
    actual = solve(jobs)
    exact(actual, expected)
    assert jobs == original
    for (kind, _, data), answer in zip(jobs, actual):
        if kind == "step":
            assert sum(answer[:-1]) == sum(data[0][:-1])
    return actual


def hand_cases(app):
    sources = {kind: source for kind, source, _ in app.generate(53, 4)}
    parts = {
        "orders": ((1, 2, 3, 1), (1, 0, 1, 2), (3, 1, 2, 0)),
        "supplies": ((1, 4, 2, 125), (1, 3, 0, 50), (2, 2, 1, 300), (3, 9, 3, 25)),
    }
    order_job = ("sum", sources["sum"], parts)
    pieces = tuple(("sum", sources["sum"], {"orders": (order,), "supplies": parts["supplies"]})
                   for order in parts["orders"])
    result = compare(app, (order_job,) + pieces)
    assert result[0] == 19 * 125 + 9 * 50 + 15 * 25 == sum(result[1:])

    weeks = tuple(("ranges", sources["ranges"],
                   {"n": n, "initial": 2, "minutes": 15, "wear": 4}) for n in range(19))
    totals = compare(app, weeks)
    assert totals[0] == 0
    for week in range(18):
        added = sum((2 + c) * (15 + 4 * (week - c)) for c in range(week + 1))
        assert totals[week + 1] - totals[week] == added

    # Two approach stops, then a four-stop round costing forty minutes.
    route = ((3, 0, 4, 5, 1, 1), (7, 9, 3, 11, 6, 13),
             ((2, 0), (2, 2), (2, 6), (4, 5), (1, 200), (3, 1), (2, 6), (0, 4)))
    pair = ((1, 0), (5, 24), ((0, 0), (1, 1), (0, 200), (1, 199), (1, 2)))
    answers = compare(app, (("walk", "", route), ("walk", "", pair)))
    assert answers[0] == ((2, 0), (1, 9), (1, 49), (1, 46), (1, 2000),
                          (5, 11), (1, 49), (0, 40))
    assert answers[1] == ((0, 0), (0, 24), (0, 2900), (0, 2895), (1, 29))


def workshop_edges(app):
    for stages in range(1, 4):
        size = stages + 2
        start = (50,) + (2, 7, 12)[:stages] + (0,)
        days = []
        for phase in range(4):
            quantity = (12, 1, 9, 5)[phase]
            rows = [[0] * (size + 1) for _ in range(size)]
            rows[0][0] = rows[0][stages] = 1
            rows[0][-1] = -quantity
            rows[1][-1] = quantity
            for i in range(2, stages + 1):
                rows[i][i - 1] = 1
            rows[-1][stages] = 180 + 150 * phase
            rows[-1][-2] = 1
            rows[-1][-1] = 850 - 250 * phase
            days.append(tuple(tuple(row) for row in rows))
            schedule = tuple(days)
            ticks = (0, 1, stages - 1, stages, stages + 1, stages + len(days), 119, 120)
            jobs = tuple(("step", "", (start, schedule, t)) for t in ticks)
            answers = compare(app, jobs)
            assert answers[0] == start
            assert answers[1][-1] == 180 * start[-2] + 850
            assert answers[3][:-1] == answers[5][:-1]
            assert answers[5][-1] > answers[3][-1]


def main(filename):
    app = load_application(filename)
    runs = 0
    for seed in range(-6, 6):
        for count in (0, 1, 2, 3, 4, 5, 7, 8, 11, 12, 15):
            compare(app, app.generate(seed, count))
            runs += 1
    for seed in (-891, 40, 20071, 2**70 + 1):
        batch = app.generate(seed, 128)
        answers = compare(app, batch)
        exact(solve(batch[::-1]), answers[::-1])
    hand_cases(app)
    workshop_edges(app)
    print(f"Passed {runs} small generated batches, four full batches and independent edge checks")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected one application file")
    main(sys.argv[1])
