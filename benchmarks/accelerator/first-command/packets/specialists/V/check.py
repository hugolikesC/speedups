"""Differential checks and independent warehouse schedule properties."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(filename):
    spec = spec_from_file_location("planning_application", filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(answer, reference):
    assert type(answer) is type(reference)
    if type(reference) is tuple:
        assert len(answer) == len(reference)
        for x, y in zip(answer, reference):
            exact(x, y)
    else:
        assert type(answer) is int and answer == reference


def compare(app, jobs):
    expected = tuple(app.direct(*job) for job in jobs)
    exact(solve(jobs), expected)
    exact(solve(jobs[::-1]), expected[::-1])
    return expected


def examples(app):
    sources = {kind: text for kind, text, _ in app.generate(17, 4)}
    # Route zero charges 63 seconds twice and 37 once. Route one takes 17.
    loads = ((0, 2, 3, 4), (1, 1, 2, 0), (0, 1, 1, 0))
    legs = ((0, 10, 3, 2), (1, 7, 5, 1), (0, 20, 4, 1))
    transfer = ("sum", sources["sum"], {"loads": loads, "legs": legs})
    aisle = tuple(
        ("ranges", sources["ranges"], {"n": n, "empty": 2, "loaded": 5, "handle": 10})
        for n in range(5)
    )
    # Moving east then turning left four times traces a 10 dm square.
    left = (
        (1, 0, 10, 0, 0, 0),
        (0, 1, 0, 10, 0, 0),
        (0, 0, 0, -1, 0, 0),
        (0, 0, 1, 0, 0, 0),
        (0, 0, 0, 0, 1, 10),
    )
    start = (0, 0, 1, 0, 50)
    patrol = tuple(("step", "", (start, (left,), t)) for t in (0, 1, 120))
    # Two feeder steps reach station 2. A complete circuit then adds 23.
    queries = ((4, 1), (4, 2), (4, 5), (2, 200), (1, 0), (4, 5))
    belt = ("walk", "", ((1, 2, 0, 2, 3), (5, 7, 11, 3, 13), queries))
    jobs = (transfer,) + aisle + patrol + (belt,)
    exact(compare(app, jobs), (
        180, 0, 0, 0, 17, 75, start, (10, 0, 0, 1, 60), (0, 0, 1, 0, 1250),
        ((3, 13), (2, 16), (2, 39), (1, 1534), (1, 0), (2, 39)),
    ))
    # The longest possible feeder chain runs into a two-station ring.
    nxt = (1, 0) + tuple(range(1, 39))
    cost = tuple(range(1, 41))
    probes = ((39, 37), (39, 38), (39, 39), (39, 200), (0, 0))
    compare(app, (("walk", "", (nxt, cost, probes)),))


def turn_patterns(app):
    directions = ((1, 0), (0, 1), (-1, 0), (0, -1))
    for period in range(1, 5):
        for turns in product(range(4), repeat=period):
            if sum(turns) % 4 == 0:
                continue
            schedule = []
            for i, turn in enumerate(turns):
                c, s = directions[turn]
                d = 19 + 11 * i
                schedule.append((
                    (1, 0, d, 0, 0, 0), (0, 1, 0, d, 0, 0),
                    (0, 0, c, -s, 0, 0), (0, 0, s, c, 0, 0),
                    (0, 0, 0, 0, 1, d),
                ))
            state = (3, -7, 0, -1, 92)
            for ticks in (2 * period, 5 * period - 1):
                data = state, tuple(schedule), ticks
                exact(solve((("step", "", data),)), (app.direct("step", "", data),))


def properties(jobs, answers):
    for (kind, text, data), answer in zip(jobs, answers):
        if kind == "sum":
            reordered = {"legs": data["legs"][::-1], "loads": data["loads"][::-1]}
            exact(solve(((kind, text, reordered),)), (answer,))
        elif kind == "ranges":
            # Reflection interchanges the distances. Two valid pairs of
            # rates with the same sum must give the same total.
            first = dict(data, empty=1, loaded=6)
            second = dict(data, empty=2, loaded=5)
            exact(solve(((kind, text, first),)), solve(((kind, text, second),)))
        elif kind == "step":
            state, schedule, ticks = data
            period = len(schedule)
            delta = 4 * period if ticks + 4 * period <= 120 else -4 * period
            continued = (state, schedule, ticks + delta)
            distance = answer[-1] + (delta // period) * sum(s[0][2] for s in schedule)
            exact(solve(((kind, text, continued),)), (answer[:-1] + (distance,),))
        else:
            # Compose two shorter forecasts for every transfer count.
            nxt, costs, queries = data
            first = tuple((v, t // 2) for v, t in queries)
            a, = solve(((kind, text, (nxt, costs, first)),))
            last = tuple((v, t - t // 2) for (v, _), (_, t) in zip(a, queries))
            b, = solve(((kind, text, (nxt, costs, last)),))
            exact(tuple((v, x + y) for (_, x), (v, y) in zip(a, b)), answer)


def check(app):
    examples(app)
    turn_patterns(app)
    for trial in range(128):
        seed = (trial - 51) * 7919
        count = trial % 13
        jobs = app.generate(seed, count)
        answers = compare(app, jobs)
        assert jobs == app.generate(seed, count)
        if trial < 32:
            properties(jobs, answers)
    for seed in (-7, 0, 2**70 + 509):
        jobs = app.generate(seed, 128)
        answers = compare(app, jobs)
        properties(jobs, answers)
        assert jobs == app.generate(seed, 128)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the designated workload.py as the sole argument")
    check(load_application(sys.argv[1]))
