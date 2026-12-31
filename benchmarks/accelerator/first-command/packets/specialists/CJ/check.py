"""Independent checks for one batch of grooming estimates."""

import sys
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_application(path):
    spec = spec_from_file_location("grooming_reports", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python workload")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert type(actual) is int and actual == expected


def check_batch(app, jobs):
    snapshot = deepcopy(jobs)
    expected = tuple(app.direct(*job) for job in jobs)
    actual = solve(jobs)
    same(actual, expected)
    same(solve(jobs[::-1]), expected[::-1])
    same(actual, expected)
    assert jobs == snapshot
    for (kind, _, data), answer in zip(jobs, actual):
        if kind == "step":
            state, schedule, ticks = data
            length = schedule[0][0][1]
            assert answer[1] == state[1] * (-1 if ticks % 2 else 1)
            assert answer[0] == (0 if answer[1] == 1 else length)
            assert 2 * ticks <= answer[2] - state[2] <= 5 * ticks
            if len(state) >= 4:
                assert answer[3] - state[3] == (answer[2] - state[2]) * length
        elif kind == "walk":
            _, costs, queries = data
            for (_, legs), (_, elapsed) in zip(queries, answer):
                assert legs * min(costs) <= elapsed <= legs * max(costs)
    return actual


def examples(app):
    # Later snow alone cannot qualify a trail. Exactly reaching the
    # threshold does qualify it, and the last storm covers both trails.
    snow = {
        "trails": ((20, 200, 4, 100), (90, 140, 3, 20)),
        "storms": ((15, 40, 0, 0), (20, 8, 3, 1), (150, 0, 20, 10)),
    }
    wedge = {"n": 2, "setup": 14, "haul": 2, "side": 1, "climb": 1}
    circuit = ((1, 0), (110, 140), ((1, 0), (1, 1), (0, 2), (0, 200), (1, 199), (0, 2)))
    jobs = (
        ("sum", app.SNOW, snow),
        ("ranges", app.WEDGE, wedge),
        ("walk", "", circuit),
        ("ranges", app.WEDGE, dict(wedge, n=0)),
        ("ranges", app.WEDGE, dict(wedge, n=1)),
        ("sum", app.SNOW, {"trails": snow["trails"][::-1], "storms": snow["storms"][::-1]}),
    )
    volume = 700 * 24 + 1100 * 120
    times = ((1, 0), (0, 140), (0, 250), (0, 25000), (0, 24890), (0, 250))
    same(check_batch(app, jobs), (volume, 65, times, 0, 14, volume))


def dispatch_depths(app):
    # Explore every generated dispatch depth, including both sides of
    # all eight thresholds. Splitting either table preserves the sum.
    trails = tuple((k, 500, 8, k) for k in range(20, 91, 10))
    def job(trail_rows, storm_rows):
        return "sum", app.SNOW, {"trails": trail_rows, "storms": storm_rows}

    for start in (5, 80):
        storms = tuple((mm, 7, 1, 0) for mm in range(start, start + 75, 5))
        whole = check_batch(app, (job(trails, storms),))[0]
        by_trail = check_batch(app, tuple(job((t,), storms) for t in trails))
        by_storm = check_batch(app, tuple(job(trails, (s,)) for s in storms))
        assert sum(by_trail) == sum(by_storm) == whole


def setup_charge(app):
    # An extra second per lift raises the total by the number of lifts.
    rates = {"haul": 8, "side": 5, "climb": 7}
    jobs = tuple(
        ("ranges", app.WEDGE, dict(rates, n=n, setup=setup))
        for n in range(19)
        for setup in (54, 55)
    )
    results = check_batch(app, jobs)
    for n, (lower, upper) in enumerate(zip(results[::2], results[1::2])):
        assert upper - lower == sum((i + 1) * (i + 2) // 2 for i in range(n))


def periods(app, jobs):
    for kind, source, data in jobs:
        if kind == "step":
            state, schedule, _ = data
            p = len(schedule)
            counts = (0, 1, p - 1, p, p + 1, 2 * p, 119, 120)
            batch = tuple((kind, source, (state, schedule, t)) for t in counts)
            replies = check_batch(app, batch)
            # Two schedule periods cancel all signed elevation changes.
            after = replies[5]
            assert after[:2] == state[:2]
            assert after[2] - state[2] == 2 * sum(m[2][-1] for m in schedule)
            if len(state) == 5:
                assert after[4] - state[4] == 2 * sum(m[4][-1] for m in schedule)
        elif kind == "walk":
            nxt, costs, _ = data
            # Section pairs occupy consecutive labels. The last outward
            # state in each circuit turns onto its own inward partner.
            first = 0
            for last in range(0, len(nxt), 2):
                if nxt[last] != last + 1:
                    continue
                length = last + 2 - first
                elapsed = sum(costs[first:last + 2])
                queries = tuple((s, length) for s in range(first, last + 2))
                assert len(queries) <= 16
                result, = check_batch(app, ((kind, source, (nxt, costs, queries)),))
                assert result == tuple((s, elapsed) for s, _ in queries)
                first = last + 2
            assert first == len(nxt)


def main(path):
    app = load_application(path)
    examples(app)
    dispatch_depths(app)
    setup_charge(app)
    check_batch(app, app.generate(0, 0))
    for trial in range(128):
        seed = 103 * trial - 6000
        check_batch(app, app.generate(seed, 1 + trial % 17))
    for seed in (-917, 0, 7319, 10**30 + 13):
        jobs = app.generate(seed, 128)
        check_batch(app, jobs)
    periods(app, app.generate(212, 52))
    print("Passed 128 small and four full batches, empty input and boundary checks")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("provide the workload as the only argument")
    main(sys.argv[1])
