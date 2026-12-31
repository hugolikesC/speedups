"""Check full ordered replies and application invariants."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def application(filename):
    path = Path(filename)
    if path.name != "workload.py":
        raise ValueError("expected the assigned workload.py")
    spec = spec_from_file_location("rink_workload", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is int:
        assert actual == expected
    else:
        assert type(expected) is tuple and len(actual) == len(expected)
        for got, want in zip(actual, expected):
            same(got, want)


def check_batch(app, jobs):
    before = deepcopy(jobs)
    expected = tuple(app.direct(*job) for job in jobs)
    actual = solve(jobs)
    same(actual, expected)
    assert jobs == before
    for (kind, _, data), answer in zip(jobs, actual):
        if kind == "step":
            initial, schedule, ticks = data
            places = [s[-2][-1] + s[-1][-1] for s in schedule]
            capacity = sum(places[t % len(places)] for t in range(ticks))
            assert sum(answer[-2:]) == capacity + sum(initial[-2:])
            assert min(answer) >= 0
    return actual


def known_examples(app):
    invoice = ("sum", app.INVOICES,
               {"bookings": ((2, 2, 1, 1), (1, 1, 0, 1), (2, 2, 1, 1)),
                "tariffs": ((1, 650, 150, 400), (2, 2100, 700, 50))})
    quotes = tuple(("ranges", app.QUOTES, {"n": n, "ice": 1800, "coach": 800})
                   for n in range(3))
    jobs = (invoice,) + quotes + (invoice,)
    assert check_batch(app, jobs) == (9950, 0, 2600, 14800, 9950)

    state = (2, 3, 5, 0, 0)
    step = ((0, 1, 0, 0, 0, 7), (0, 0, 1, 0, 0, 8), (0, 0, 0, 0, 0, 9),
            (1, 0, 0, 1, 0, 4), (-1, 0, 0, 0, 1, 96))
    jobs = tuple(("step", "", (state, (step,), t)) for t in range(5))
    assert check_batch(app, jobs) == (
        state, (10, 13, 9, 6, 94), (20, 17, 9, 20, 180),
        (24, 17, 9, 44, 256), (24, 17, 9, 72, 328))

    # Rebooking fares telescope to the price change plus one fee per move.
    prices = (700, 920, 650, 1500, 1000, 1800)
    nxt = (1, 2, 0, 2, 3, 4)
    fees = tuple(prices[j]-prices[i]+40 for i, j in enumerate(nxt))
    requests = ((5, 0), (5, 1), (5, 2), (5, 3), (5, 4), (5, 200),
                (0, 3), (1, 190), (4, 200), (5, 1))
    replies, = check_batch(app, (("walk", "", (nxt, fees, requests)),))
    for (start, ticks), (end, amount) in zip(requests, replies):
        assert amount == prices[end]-prices[start]+40*ticks
    assert replies[5] == (1, 7120)


def check_sessions(app):
    # Cover each queue length and period, including partial first and last
    # periods. Once the opening queues have drained, waiting counts repeat.
    covered = set()
    for seed in range(180):
        jobs = app.generate(seed, 4)
        state, days, _ = next(data for kind, _, data in jobs if kind == "step")
        shape = len(state)-2, len(days)
        if shape in covered:
            continue
        covered.add(shape)
        lead, period = shape
        steps = tuple(("step", "", (state, days, t)) for t in range(13))
        answers = check_batch(app, steps)
        for t in range(lead, len(answers)-period):
            assert answers[t][:-2] == answers[t+period][:-2]
    assert len(covered) == 12


def main(filename):
    app = application(filename)
    assert solve(()) == ()
    for trial in range(144):
        seed = (trial+1)*7919*(-1)**trial
        check_batch(app, app.generate(seed, 1+trial % 8))
    for seed in (0, -31, 2**77+97):
        jobs = app.generate(seed, 128)
        answers = check_batch(app, jobs)
        same(solve(jobs[::-1]), answers[::-1])
        same(solve(jobs[:29]) + solve(jobs[29:]), answers)
    known_examples(app)
    check_sessions(app)
    print("Checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply one workload.py argument")
    main(sys.argv[1])
