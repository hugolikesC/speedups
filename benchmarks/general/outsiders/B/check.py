"""Compare complete answers with the supplied trial and an independent oracle."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def oracle(segment):
    if not segment:
        return None
    # Work backwards, comparing each potential summit to its lowest later point.
    floor = segment[-1]
    loss = 0
    for height in reversed(segment):
        floor = min(floor, height)
        loss = max(loss, height - floor)
    return min(segment), max(segment), loss


def exact(actual, expected):
    assert type(actual) is tuple and actual == expected
    for value in actual:
        if value is not None:
            assert type(value) is tuple and len(value) == 3
            assert all(type(field) is int for field in value)


def check_job(job, methods, saved=None):
    op, road, windows = job
    assert op == "pressure" and type(op) is str and type(job) is tuple
    assert type(road) is type(windows) is tuple and all(type(x) is int for x in road)
    assert all(type(p) is tuple and len(p) == 2 and type(p[0]) is type(p[1]) is int
               and 0 <= p[0] <= p[1] <= len(road) for p in windows)
    assert len(repr(job)) < 1 << 20
    expected = tuple(oracle(road[a:b]) for a, b in windows)
    assert len(repr(expected)) < 1 << 20
    for method in methods:
        output = method(job)
        exact(output, expected)
        if saved is not None:
            saved.append((output, expected))


def main():
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py PATH_TO_TRIAL")
    trial = load("target", sys.argv[1])
    app = load("atlas", Path(__file__).with_name("workloads.py"))
    methods = (trial.direct, trial.strong, trial.optimized, app.special)
    names = app.label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved, previous = [], {}
    for seed in (1, 2):
        jobs = app.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == app.cases(seed) and jobs["ordinary"][1] == jobs["adverse"][1]
        for name, job in jobs.items():
            if name in previous:
                assert job[1] != previous[name][1] and job[2] != previous[name][2]
            previous[name] = job
            check_job(job, methods, saved)
            _, road, windows = job
            visits = sum(b-a for a, b in windows)
            assert (len(road)-1) % 40 == 0 and visits < 100000
            assert (visits > len(road)) == (name == "ordinary")
            print(seed, name, len(road), "samples", len(windows), "ranges", visits, "positions")

    check_job(("pressure", (), ()), methods)
    check_job(("pressure", (), ((0, 0), (0, 0))), methods)
    heights = (-9, 7, 7, 1, 1, 2**100, -1, -1, 11)
    check_job(("pressure", heights, ((2, 4), (5, 7), (0, 9), (8, 8), (4, 8), (2, 4))), methods)
    check_job(("pressure", heights, ((0, 4), (4, 9))), methods)
    for n in range(7):
        windows = tuple((a, b) for b in range(n, -1, -1) for a in range(b+1))
        for road in product((-1, 0, 1), repeat=n):
            check_job(("pressure", road, windows + windows[:2]), methods)
    for output, expected in saved:
        exact(output, expected)
    print("OK both seeds, 1093 exhaustive short profiles, boundary cases and saved replies")


if __name__ == "__main__":
    main()
