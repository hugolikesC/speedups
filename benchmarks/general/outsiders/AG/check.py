"""Run with python3 -B check.py PATH_TO_TRIAL_PY."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def reference(job):
    kind, initial, views, edits = job
    assert kind == "keypad" and len(initial) % 4 == 0
    assert all(type(v) is int and 0 <= v < len(initial) // 4 for v in initial)
    assert all(type(p) is bytes and all(c < 4 for c in p) for p in views)
    moves = [list(initial[i:i + 4]) for i in range(0, len(initial), 4)]
    snapshots = []
    live = set()
    builds = 1
    direct_runs = 1
    for step in (None,) + edits:
        if step is not None:
            slot, value = step
            assert 0 <= slot < len(initial) and 0 <= value < len(moves)
            point, direction = divmod(slot, 4)
            if moves[point][direction] != value:
                direct_runs += 1
                builds += (point, direction) in live
            moves[point][direction] = value
        live = set()
        endpoints = []
        for route in views:
            point = 0
            for direction in route:
                live.add((point, direction))
                point = moves[point][direction]
            endpoints.append(point)
        snapshots.append(tuple(endpoints))
    prefixes = {p[:i] for p in views for i in range(1, len(p) + 1)}
    return tuple(snapshots), (sum(map(len, views)), len(prefixes), direct_runs, builds)


def check(job, trial):
    expected, counts = reference(job)
    saved = []
    for method in (special, trial.direct, trial.strong, trial.optimized):
        actual = method(job)
        assert type(actual) is tuple
        assert all(type(s) is tuple and all(type(x) is int for x in s) for s in actual)
        assert actual == expected, (method.__name__, job)
        saved.append(actual)
    return saved, expected, counts


def edges():
    tiny = (1, 0, 0, 0, 1, 0, 1, 1, 2, 0, 2, 2)
    # Diversion leaves the end unchanged. The next edit uses the new path.
    updates = ((0, 2), (9, 2), (5, 2), (9, 2), (0, 1), (5, 0))
    pair = bytes((0, 1))
    yield "keypad", tiny, (), updates
    yield "keypad", tiny, (b"",), ()
    yield "keypad", tiny, (pair,), updates
    yield "keypad", tiny, (pair, b"", pair, bytes((0,)), pair * 3), updates
    # Duplicates, prefix endings, repeated loops and edits on unvisited edges.
    paths = tuple(bytes(p) for p in product(range(4), repeat=3))
    for a, b in product(range(3), repeat=2):
        edits = ((0, a), (0, b), (11, 2), (3, 2), (11, 0), (0, a))
        yield "keypad", tiny, paths + paths[:3], edits


def main(path):
    spec = spec_from_file_location("trial_under_test", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(n) is str and n.isascii() and 0 < len(n) <= 80 for n in names)
    retained = []
    previous = {}
    print("seed case routes edits commands prefixes direct_runs prefix_runs")
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, job in jobs.items():
            assert job != previous.get(name) and len(repr(job)) < 2**20
            assert type(job) is tuple and all(type(t) is tuple for t in job[1:])
            results, expected, counts = check(job, trial)
            assert len(repr(expected)) < 2**20
            retained.append((results, expected))
            print(seed, name, len(job[2]), len(job[3]), *counts)
        assert jobs == cases(seed)
        previous = jobs
    for count, job in enumerate(edges(), 1):
        check(job, trial)
    assert all(all(a == b for a in results) for results, b in retained)
    print(count, "extra jobs passed and saved answers rechecked")


if __name__ == "__main__":
    main(sys.argv[1])
