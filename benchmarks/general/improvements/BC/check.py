"""Exact differential checks on the two reviewed modules passed on the command line."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def compare(methods, label, job, *, probe=False):
    replies = [method(job) for method in methods]
    expected = replies[0]
    for method, actual in zip(methods[1:], replies[1:]):
        if not exact(actual, expected):
            first = next((i for i, (a, b) in enumerate(zip(actual, expected))
                          if not exact(a, b)), None)
            if probe and method is not improved:
                print(label, method.__name__, "differs at reply", first, actual, expected)
            else:
                raise AssertionError((label, method.__name__, first))
    return replies


def sample(kind, rng):
    if kind == "document":
        return rng.choice(("", "* ", "* edit", "stop", "* marked", " * other"))
    if kind == "stock":
        return rng.choice((-90, -64, -2, -1, 0, 1, 2, 64, 90))
    anchor = None if rng.randrange(8) else rng.randrange(-10, 11)
    return (anchor,) + tuple(rng.randrange(-5, 6) for _ in range(4))


def mixed(kind, seed):
    rng = Random(seed)
    n = 73
    initial = tuple(sample(kind, rng) for _ in range(n))
    jobs = []
    for _ in range(110):
        patch = [(rng.randrange(n), sample(kind, rng)) for _ in range(rng.randrange(8))]
        if patch and rng.randrange(3) == 0:
            i = patch[0][0]
            patch.append((i, initial[i]))
        k = rng.choice((0, 1, n, 31, 32, 33, 63, 64, 65, rng.randrange(n + 1)))
        jobs.append((tuple(patch), k))
    jobs.extend(((), k) for k in (n, 0, n))
    return kind, initial, tuple(jobs)


def boundaries(kind, normal, changed):
    # Leave two partial repairs outstanding. A cancelled write at the first
    # boundary must not hide the changed state entering that row.
    rows = (normal,) * 21
    return kind, rows, (
        (((8, changed),), 0), (((8, normal),), 4), ((), 21),
        (((0, changed),), 12), (((1, changed),), 4),
        (((4, changed), (4, normal), (12, normal)), 8),
        (((18, changed), (10, changed), (10, normal)), 2),
        ((), 20), ((), 21), (((0, normal), (1, normal)), 1),
        ((), 5), ((), 10), ((), 11), ((), 17), ((), 19), ((), 21))


def cancellation(kind, normal, changed):
    n = 256
    jobs = [((), n)]
    for _ in range(24):
        jobs.append((((1, changed),), 1))
        jobs.append((((1, normal),), n))
    return kind, (normal,) * n, tuple(jobs)


def overlapping_views(kind, normal, changed):
    # Every tail edit is observed, while the other eight reports stay valid.
    jobs = [((), 192)]
    for row in (changed, normal) * 5:
        jobs.append((((191, row),), 192))
        jobs.extend(((), k) for k in range(16, 129, 16))
    return kind, (normal,) * 192, tuple(jobs)


def references(result):
    return sum({id(reply): len(reply) for reply in result}.values())


def sensor_edges(magnitude):
    # Cross the signed packing limits, return within them, then split the
    # translated range with resets, deferred writes and overlapping edits.
    n = 81
    relative = (None, -3, 5, -4, 2)
    initial = ((magnitude, 0, 0, 0, 0),) + (relative,) * (n - 1)
    jobs = [((), n)]
    for d in (1, -3, 8, 32767, -32769, 1 << 31, -(1 << 64), 11, -12, 3):
        jobs.append((((0, (magnitude, d, 0, 0, 0)),), n))
    absolute = (0, -4, 3, 2, -7)
    jobs.extend((
        (((32, absolute), (2, absolute), (1, absolute), (2, relative)), 2),
        (((0, absolute), (70, absolute)), 41),
        (((32, relative), (1, relative)), 1),
        ((), 33), ((), n),
        (((70, relative), (0, relative)), n), ((), 0), ((), n)))
    return "sensor", initial, tuple(jobs)


def run(trial, rival):
    methods = trial.direct, trial.strong, trial.optimized, rival.competitor, improved
    print("unique reply slots in method order", *(m.__name__ for m in methods))
    for seed in (1, 2):
        for label, job in trial.cases(seed).items():
            results = compare(methods, (seed, label), job)
            print(seed, label, len(job[1]), "rows", len(job[2]), "reports",
                  "slots", *(references(r) for r in results))

    for kind, normal, changed in (
            ("stock", 0, 1), ("document", "* item", "plain"),
            ("sensor", (None, 0, 0, 0, 0), (None, 1, 0, 0, 0))):
        compare(methods, "empty", (kind, (), ()))
        compare(methods, "zero", (kind, (), (((), 0), ((), 0))))
        compare(methods, "boundaries", boundaries(kind, normal, changed))
        # Every placement of three read cuts during an edit and restoration.
        for a, b, c in product(range(5), repeat=3):
            cuts = (((), 4), (((0, changed),), a), (((1, changed),), b),
                    (((0, normal), (1, normal)), c), ((), 4))
            compare(methods, (kind, a, b, c), (kind, (normal,) * 4, cuts))
        for seed in (1, 2):
            compare(methods, ("mixed", seed, kind), mixed(kind, seed))
        replies = compare(methods, "cancel", cancellation(kind, normal, changed))
        counts = [len({id(t) for t in result[::2]}) for result in replies]
        print(kind, "cancelled writes, distinct full tuples", *counts)
        assert counts[-1] == 1
        views = compare(methods, "views", overlapping_views(kind, normal, changed))
        print(kind, "multiple views, unique slots", *(references(r) for r in views))
        assert references(views[-1]) == 2688
        # All rows change on every request. The queues have nothing to save.
        jobs = tuple((tuple((i, value) for i in reversed(range(67))), 67)
                     for value in (changed, normal) * 4)
        compare(methods, "dense", (kind, (normal,) * 67, jobs))

    for magnitude in (0, -(1 << 20), 1 << 40, -(1 << 100)):
        compare(methods, "signed ranges", sensor_edges(magnitude))
    compare(methods, "excess", ("stock", (200, -300, 3),
                                 (((), 3), (((0, 70), (1, -100)), 3))))
    compare(methods, "renaming", ("document", ("* ", "* item", "stop", "*  "),
                                   (((), 4), (((1, "* café"), (2, "")), 4))))
    print("All integer and text cases agree")
    # Separate numeric robustness probe, beyond the supplied integer examples.
    probe = ("sensor", ((None, 1e16, 0, 0, 0), (None, 1.0, 0, 0, 0)),
             (((), 2), (((0, (None, 0.0, 0, 0, 0)),), 2)))
    compare(methods, "rounding probe", probe, probe=True)
    compare(methods, "numeric type probe",
            ("stock", (0,), (((), 1), (((0, 0.0),), 1))), probe=True)
    print("Improved matches direct on both numeric probes")


if __name__ == "__main__":
    _, trial_path, competitor_path = sys.argv
    run(load("original", trial_path), load("challenger", competitor_path))
