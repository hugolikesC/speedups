"""Compare the batch solver with the supplied application and independent laws."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load(path):
    spec = spec_from_file_location("ferry_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same_types(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for a, b in zip(got, want):
            same_types(a, b)
    else:
        assert type(got) is int


def check_batch(app, jobs):
    snapshot = deepcopy(jobs)
    expected = tuple(app.direct(*job) for job in jobs)
    got = solve(jobs)
    assert jobs == snapshot
    same_types(got, expected)
    assert got == expected
    return got


def boarding(queue, arrivals, ticks):
    s = len(queue)
    state = queue + (0, 0)
    # Construct the rows by following a single passenger through one tick.
    tail = []
    for station in range(1, s):
        tail.append(tuple(int(j == station - 1) for j in range(s + 3)))
    tail.append((0,) * (s - 1) + (1, 1, 0, 0))
    tail.append((1,) * s + (0, 1, 0))
    schedule = tuple(((0,) * (s + 2) + (size,), *tail) for size in arrivals)
    return "step", "", (state, schedule, ticks)


def check_boarding(app):
    for queue in ((0,), (9, 1), (2, 8, 4)):
        s = len(queue)
        for arrivals in ((0,), (9,), (1, 6), (0, 7, 4), (9, 3, 1, 5)):
            times = (0, 1, 2, 3, 4, 7, 8, 9, 119, 120)
            jobs = tuple(boarding(queue, arrivals, t) for t in times)
            for ticks, result in zip(times, check_batch(app, jobs)):
                # Count the lifetime of each separate cohort up to the horizon.
                incoming = [arrivals[i % len(arrivals)] for i in range(ticks)]
                assert sum(result[:-1]) == sum(queue) + sum(incoming)
                initial = sum(size * min(ticks, s - i) for i, size in enumerate(queue))
                later = sum(size * min(ticks - i - 1, s) for i, size in enumerate(incoming))
                assert result[-1] == initial + later


def check_connections(app):
    for size, length in ((2, 2), (40, 2), (40, 11)):
        nxt = tuple((i + 1) % length if i < length else i - 1 for i in range(size))
        cost = tuple(6 + i % 17 if i < length else 1 + i % 8 for i in range(size))
        depth = size - length
        queries = tuple((size - 1, steps) for steps in (
            0, 1, max(0, depth - 1), depth, depth + 1, depth + length, 199, 200,
        )) + tuple((i, 3 * length) for i in (0, length - 1))
        answers, = check_batch(app, (("walk", "", (nxt, cost, queries)),))
        lap = sum(cost[:length])
        assert answers[0] == (size - 1, 0)
        assert answers[3] == (length - 1, sum(cost[length:]))
        assert answers[5] == (length - 1, sum(cost[length:]) + lap)
        assert answers[-2:] == ((0, 3 * lap), (length - 1, 3 * lap))


def check_totals(app):
    source = {kind: text for kind, text, _ in app.generate(73, 4)}
    sailings = tuple((101 + 3 * i, 16, 0, 6) for i in range(12))
    bookings = ((134, 5, 3, 24), (101, 1, 0, 74))
    wait = ("sum", source["sum"], {"sailings": sailings, "bookings": bookings})
    assert check_batch(app, (wait, wait)) == (68, 68)
    singleton = ("sum", source["sum"], {
        "sailings": ((101, 7, 20, 1),), "bookings": ((101, 5, 3, 74),) * 18,
    })
    assert check_batch(app, (singleton,)) == (18 * 8 * 86,)
    for change in (-1, 0, 1):
        # Adjacent horizons can share the starting duration even when
        # the generator raises its lower bound on decreasing schedules.
        riders = 0
        for j in range(18):
            minutes = 5 + j if change < 0 else 4
            jobs = tuple(("ranges", source["ranges"], {
                "n": n, "first": 26, "minutes": minutes, "change": change,
            }) for n in (j, j + 1))
            before, after = check_batch(app, jobs)
            if not j:
                assert before == 0
            riders += 26 + j
            assert after - before == riders * (minutes + j * change)


def main(app):
    for seed in range(-64, 64):
        check_batch(app, app.generate(seed, 1 + seed % 17))
    for seed in (0, -17, 981701, 2**75 + 311):
        jobs = app.generate(seed, 128)
        result = check_batch(app, jobs)
        assert solve(jobs[::-1]) == result[::-1]
        assert solve(jobs[:3]) + solve(jobs[3:]) == result
    check_totals(app)
    check_boarding(app)
    check_connections(app)
    print("All checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the path to workload.py")
    main(load(sys.argv[1]))
