"""Compare with the supplied literal calculations and physical invariants."""

import importlib.util
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("equipment", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def exact(actual, expected):
    assert type(actual) is type(expected) and actual == expected, (actual, expected)
    if type(expected) is tuple:
        for value, reference in zip(actual, expected):
            exact(value, reference)


def compare(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    result = solve(jobs)
    exact(result, expected)
    for (kind, _, data), value in zip(jobs, result):
        if kind == "step":
            state, schedule, ticks = data
            writes = tuple(sum(row[-1] for row in phase) for phase in schedule)
            rounds, tail = divmod(ticks, len(schedule))
            assert sum(value) == sum(state) + rounds * sum(writes) + sum(writes[:tail])
        if kind == "walk":
            for (start, hops), pair in zip(data[2], value):
                if hops == 0:
                    assert pair == (start, 0)
    return result


def quote_checks(app):
    # Splitting a lot preserves stock and price. An equal rating must fit.
    quote = app.SUM_SOURCE
    head = (2500, 650, 50, 3)
    rig = (2500, 3000, 125, 4)
    split = (2500, 3000, 125, 2)
    heavy = (4000, 3000, 125, 1)
    jobs = (
        ("sum", quote, {"rigs": (rig,), "heads": (head,)}),
        ("sum", quote, {"rigs": (heavy, split, split), "heads": (head, head)}),
        ("sum", quote, {"rigs": (heavy, heavy), "heads": (head, head)}),
    )
    price = (3000 + 125 + 650 + 50) * 4 * 3
    exact(compare(app, jobs), (price, 2 * price, 0))
    ranges = tuple(("ranges", app.RANGES_SOURCE, dict(n=n, lead=2, burst=5, frame_mb=24))
                   for n in range(19))
    values = compare(app, ranges)
    assert values[0] == 0
    for n in range(1, 19):
        assert values[n] - values[n-1] == 24 * (2*n + 5*n*(n+1)//2)


def carousel_checks(app):
    for size in range(2, 6):
        state = tuple(i * 751 for i in range(size))
        for phases in range(1, 5):
            for bits in product((0, 1), repeat=phases - 1):
                matrices = []
                for index, move in enumerate(bits + (1,)):
                    written = (6 + index) * 25
                    rows = []
                    for slot in range(size):
                        old = (slot + move) % size
                        row = tuple(int(j == old) for j in range(size))
                        rows.append(row + (written if old == 0 else 0,))
                    matrices.append(tuple(rows))
                ticks = tuple(range(2 * phases + 1)) + (phases * size, 117, 118, 119, 120)
                jobs = tuple(("step", "", (state, tuple(matrices), t)) for t in ticks)
                compare(app, jobs)


def tour_checks(app):
    order = (4, 2, 0, 1, 5, 3, 6)
    costs = (-100, -10, 0, 240, -180, -300, 50)
    for entry in range(len(order)-1):
        nxt = [0] * len(order)
        for a, b in zip(order, order[1:] + (order[entry],)):
            nxt[a] = b
        jobs = []
        for start in order:
            queries = tuple((start, hops) for hops in (0, 1, 2, 6, 7, 8, 14, 15, 199, 200))
            jobs.append(("walk", "", (tuple(nxt), costs, queries)))
            for query in (queries[0], queries[6], queries[7]):
                jobs.append(("walk", "", (tuple(nxt), costs, (query,))))
        compare(app, tuple(jobs))


def main(path):
    app = load_application(path)
    for seed in range(-69, 70):
        count = seed % 13
        batch = app.generate(seed, count)
        results = compare(app, batch)
        assert batch == app.generate(seed, count)
        exact(solve(batch[::-1]), results[::-1])
    for seed in (0, -1, 102938475, 2**72 + 91):
        batch = app.generate(seed, 128)
        result = compare(app, batch)
        exact(solve(batch[:59]) + solve(batch[59:]), result)
    quote_checks(app)
    carousel_checks(app)
    tour_checks(app)
    print("All batch and invariant checks passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass workload.py as the only argument.")
    main(sys.argv[1])
