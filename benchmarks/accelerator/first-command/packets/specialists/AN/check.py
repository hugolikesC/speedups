"""Compare saved batch replies to the assigned theatre workload."""

import importlib.util
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("cart_application", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert type(expected) is int and actual == expected


def compare(app, jobs):
    snapshot = deepcopy(jobs)
    expected = tuple(app.direct(*job) for job in jobs)
    assert jobs == snapshot
    actual = solve(jobs)
    assert jobs == snapshot
    exact(actual, expected)
    return actual


def totals(app):
    props = ((0, 2, 3, 4), (1, 4, 2, 6), (0, 1, 1, 1))
    cues = ((0, 3, 5, 6), (1, 2, 4, 2), (0, 1, 2, 2))
    crew = ("sum", app.SUM, {"props": props, "cues": cues})
    drills = tuple(("ranges", app.RANGES, {"n": n, "change": 30, "reset": 20})
                   for n in (0, 1, 3, 18))
    jobs = (crew,) + drills + (crew,)
    saved = compare(app, jobs)
    # The three cues require 147, 112 and 28 seconds respectively.
    exact(saved, (287, 0, 50, 420, 171*20 + 1140*30, 287))
    compare(app, jobs[::-1])
    exact(saved, solve(jobs))


def rotations(app):
    for d in range(2, 6):
        state = tuple(2*i - 4 for i in range(d))
        matrices = []
        for step in range(4):
            rows = []
            for i in range(d):
                if step == 0:
                    origin = (i + 1) % d
                elif step == 1:
                    origin = d - 1 - i
                elif step == 2:
                    origin = i
                else:
                    origin = 1 - i if i < 2 else i
                row = tuple(int(j == origin) for j in range(d))
                rows.append(row + ((3*i + step) % 9 - 4,))
            matrices.append(tuple(rows))
            schedule = tuple(matrices)
            durations = (0, 1, 2, 3, 4, 5, 7, 8, 9, 17, 43, 118, 119, 120)
            jobs = tuple(("step", "", (state, schedule, t)) for t in durations)
            replies = compare(app, jobs)
            # A permutation preserves total stock. Only the offsets
            # contribute to its change, regardless of the routing.
            changes = [sum(row[-1] for row in matrix) for matrix in schedule]
            for t, reply in zip(durations, replies):
                q, r = divmod(t, len(schedule))
                assert sum(reply) == sum(state) + q*sum(changes) + sum(changes[:r])


def retakes(app):
    pair = ((1, 0), (-8, 12), ((0, 0), (0, 200), (1, 199), (1, 1), (0, 200)))
    exact(compare(app, (("walk", "", pair),)),
          (((0, 0), (0, 400), (0, 408), (0, 12), (0, 400)),))
    for n in (4, 9, 40):
        for head in (0, 1, n-2):
            nxt = tuple(i + (2 if i < n-2 and i % 3 != 1 else 1)
                        for i in range(n-1)) + (head,)
            costs = tuple((i * 5) % 21 - 8 for i in range(n))
            cases = []
            for start in range(n):
                queries = tuple((start, t) for t in (0, 1, 2, n-1, n, n+1, 2*n, 199, 200))
                cases.append(("walk", "", (nxt, costs, queries)))
            compare(app, tuple(cases))
    cancel = ((1, 2, 3, 0), (-2, 5, 4, -7), ((3, 200), (2, 199), (3, 0)))
    exact(compare(app, (("walk", "", cancel),)), (((3, 0), (1, -5), (3, 0)),))


def batches(app):
    for i in range(144):
        seed = i * 937 - 67411
        count = (7 * i) % 16
        jobs = app.generate(seed, count)
        assert jobs == app.generate(seed, count)
        compare(app, jobs)
    for seed in (0, 1, -952, 10**24 + 123):
        jobs = app.generate(seed, 128)
        answers = compare(app, jobs)
        assert len(answers) == 128
        cut = 79
        exact(solve(jobs[:cut]) + solve(jobs[cut:]), answers)
        exact(solve(jobs[::-1]), answers[::-1])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload.py as the only argument")
    application = load_application(sys.argv[1])
    totals(application)
    rotations(application)
    retakes(application)
    batches(application)
