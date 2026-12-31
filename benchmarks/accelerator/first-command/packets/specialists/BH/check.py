"""Differential and hand-calculated controls for the production lot."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from specialist import solve
finally:
    sys.path.pop(0)


def load(path):
    spec = spec_from_file_location("production", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python workload")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for item, target in zip(got, want):
            exact(item, target)
    else:
        assert type(want) is int and got == want, (got, want)


def compare(app, jobs):
    snapshot = tuple((k, s, d.copy() if type(d) is dict else d) for k, s, d in jobs)
    expected = tuple(app.direct(*job) for job in jobs)
    actual = solve(jobs)
    assert jobs == snapshot
    exact(actual, expected)
    for (kind, _, data), answer in zip(jobs, actual):
        if kind == "step":
            assert sum(answer) == sum(data[0]) and min(answer) >= 0
        if kind == "walk":
            assert all(0 <= pos < len(data[0]) for pos, _ in answer)
    return actual


def generated(app):
    for i in range(144):
        seed = (i + 1) * (-173 if i % 2 else 907)
        batch = app.generate(seed, i % 13)
        compare(app, batch)
    for seed in (0, -2, 17, 10**25):
        jobs = app.generate(seed, 128)
        answers = compare(app, jobs)
        # Neither the shuffled operations nor the partial final lot need
        # to rely on another job being present in the same batch.
        exact(solve(jobs[:7]), answers[:7])
        exact(solve(jobs[::-1]), answers[::-1])
        for i in range(0, 128, 4):
            lot = {kind: data for kind, _, data in jobs[i:i + 4]}
            copies = sum(q * capacity + loose for _, q, capacity, loose in lot["sum"]["orders"])
            assert copies == lot["ranges"]["copies"] == sum(lot["step"][0])


def transfer(d, rate):
    # Place each old coordinate in its receiving station.
    rows = [[0] * (d + 1) for _ in range(d)]
    rows[0][0] = 1
    rows[0][-1] = -rate
    rows[1][-1] = rate
    for source in range(1, d):
        rows[min(source + 1, d - 1)][source] = 1
    return tuple(tuple(row) for row in rows)


def examples(app):
    text = {kind: source for kind, source, _ in app.generate(0, 4)}
    orders = ((1, 2, 6, 1), (2, 1, 8, 0), (1, 1, 4, 2))
    trays = ((1, 3, 2, 0), (1, 1, 1, 2), (2, 5, 1, 1), (3, 0, 1, 2))
    line = ((21, 1, 0, 1, 4), (transfer(5, 1), transfer(5, 0)), 2)
    drum = ((1, 2, 3, 4, 2), (60, -35, 5, -12, 2),
            ((0, 0), (0, 2), (0, 5), (4, 1), (3, 6), (1, 11), (0, 5)))
    jobs = (
        ("walk", "", drum),
        ("sum", text["sum"], {"orders": orders, "trays": trays}),
        ("step", "", line),
        ("ranges", text["ranges"], {"n": 4, "copies": 27}),
    )
    # Nineteen copies need nine pieces each and eight need seven.
    # Each copy of this four-face set has 30 pips.
    exact(compare(app, jobs), (
        ((0, 0), (2, 25), (2, 20), (2, 2), (3, -10), (3, -45), (2, 20)),
        227, (20, 0, 1, 1, 5), 810,
    ))
    doubled = {"orders": orders * 2, "trays": trays}
    exact(compare(app, (("sum", text["sum"], doubled),)), (454,))
    for n in range(4, 19):
        runs = tuple(("ranges", text["ranges"], {"n": n, "copies": copies})
                     for copies in (4, 8))
        small, large = compare(app, runs)
        assert large == 2 * small


def boundaries(app):
    for d in range(2, 6):
        state = (320,) + (2, 1, 0)[:d - 2] + (44,)
        for period in range(1, 5):
            cycle = tuple(transfer(d, q) for q in (2, 0, 1, 2)[:period])
            for ticks in (0, 1, 2, 3, period - 1, period, period + 1, 120):
                compare(app, (("step", "", (state, cycle, ticks)),))

    # The repeating part has zero total drift in each case.
    for nxt, cost in (((1, 0), (35, -35)),
                      ((1, 2, 3, 4, 5, 4), (-180, 0, 180, -1, -35, 35))):
        for start in range(len(nxt)):
            queries = tuple((start, t) for t in (0, 1, 3, 4, 5, 6, 7, 198, 199, 200))
            got, = compare(app, (("walk", "", (nxt, cost, queries)),))
            assert got[-3] == got[-1]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply workload.py as the only argument")
    application = load(sys.argv[1])
    generated(application)
    examples(application)
    boundaries(application)
    print("ok")
