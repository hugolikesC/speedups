"""Differential checks for the two reviewed reference modules and the new method."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _equal(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(_equal(x, y) for x, y in zip(a, b))
    return a == b


def _examples():
    for kind in ("quote", "trip", "pixel"):
        yield kind, (), (), ()
        yield kind, (), (), ((0, None),)
    yield "quote", ((1, 2), (1, -2)), ((), ((1, 0),)), ()
    yield ("quote", ((2, 0),),
           (((1, 0), (1, 0)), ((2, 3), (1, 2), (1, -2)), ((1, 5), (3, 1))),
           ((1, -7), (2, None), (1, 0), (1, None), (2, 5), (1, 9)))
    yield ("quote", ((1, 2),), (((1, 2), (1, 3), (3, 1)), ((1, 4),)),
           ((1, None), (1, -1), (1, 0)))
    huge = 10 ** 45
    yield ("quote", ((-1, huge),), (((-1, -huge),),) * 73,
           ((-1, None), (-1, -huge), (-1, 0), (-1, None)))
    yield "trip", (), ((91, 0), (0, 100)), ()
    # The first reroute leaves the answer equal but changes its next dependency.
    yield ("trip", ((0, (1, 1)), (1, (3, 4)), (2, (3, 4))), ((0, 2),),
           ((0, (2, 1)), (1, None), (2, (4, 2)), (0, (1, 1))))
    yield ("trip", ((1, (2, 4)), (2, (3, 7)), (3, (1, -2))),
           ((1, 0), (1, 1), (1, 2), (1, 61), (2, 62), (3, 63), (4, 70)),
           ((2, (2, -1)), (4, (1, 0)), (3, None), (2, (3, 7)),
            (3, (1, -2)), (1, None), (1, None), (1, (2, 4))))
    # A later write in the prefix outlives several earlier writes in the suffix.
    yield ("trip", tuple((i, (i + 1, 3)) for i in range(9)),
           ((0, 10), (3, 6), (1, 13), (0, 10)),
           ((8, (9, 5)), (8, (9, 5)), (5, (7, 6)), (8, None), (3, (4, 4)),
            (8, (1, 2)), (1, None), (5, None), (0, (8, 7)), (1, (2, 0))))
    yield ("pixel", ((0, (255, 1)), (2, (127, 254))),
           ((), (0,), (2, 2, 0), (1, 0, 2, 1)), ())
    yield ("pixel", ((1, (1, 127)), (2, (250, 0)), (3, (4, 255))),
           ((1, 2, 1, 3), (1, 1, 3), (1, 2), (1, 2)),
           ((1, None), (1, (1, 128)), (2, (8, 254)), (3, None), (1, (64, 255))))
    # Tail repairs while the front is opaque, then switch between cached opacities.
    yield ("pixel", ((2, (12, 160)),), ((1,), (1, 2, 2), (1, 2, 3), (1, 4)),
           ((1, (123, 127)), (1, (77, 128)), (1, (0, 255)), (2, (7, 96)),
            (3, (30, 1)), (2, None), (1, (77, 128)), (1, (123, 127)),
            (3, (19, 255)), (1, None), (1, (0, 0)), (2, (10, 0))))
    yield "trip", ((0, (1, 3)), (1, (2, 4)), (2, (0, 5))), ((0, 303),), ()


def _short_streams():
    # Vary order, repeated writes, hidden dependencies and first insertions.
    for changes in product(((1, None), (1, 0), (1, 5), (2, 7), (2, None)), repeat=3):
        yield ("quote", ((2, 7),), (((1, 0), (1, 1), (2, 1)), ((2, 1),), ()), changes)
    for changes in product(((1, None), (1, (1, 0)), (1, (2, 2)), (2, None),
                            (2, (1, -2)), (3, (1, 3))), repeat=3):
        yield ("trip", ((2, (3, 1)), (1, (2, 2))),
               ((1, 12), (3, 2), (1, 1), (2, 7), (1, 12)), changes)
    choices = ((1, None), (1, (0, 255)), (1, (37, 128)), (1, (12, 128)),
               (2, None), (2, (62, 127)), (3, (255, 1)))
    for changes in product(choices, repeat=3):
        initial = ((1, (0, 0)), (2, (10, 255)))
        yield "pixel", initial, ((1, 2, 2), (1, 3), (1, 2, 3)), changes
        yield "pixel", initial, ((1, 2, 3), (2, 1, 1), (), (3, 2, 1)), changes


def _stress():
    yield ("coalesced lines", ("quote", ((1, 4),), (((1, 2),) * 128,),
                               tuple((1, x) for x in range(5, 21))))
    chain = tuple((i, (i + 1, 1)) for i in range(128))
    yield ("late changes", ("trip", chain, ((0, 128),),
                            tuple((127, (128, x)) for x in range(2, 18))))
    # Entire route changes, and most setup belongs to addresses never visited.
    unrelated = tuple((500 + i, (i, i)) for i in range(128))
    switches = tuple((0, (1 + 64 * (i % 2), 2)) for i in range(16))
    yield "early reroutes", ("trip", chain, ((0, 64),), unrelated + switches)
    initial = ((0, (50, 128)),) + tuple((i, (100, 255)) for i in range(1, 17))
    yield ("sparse rear changes",
           ("pixel", initial, tuple((0, i) for i in range(1, 17)),
            ((0, (35, 128)),) + tuple((i, (200, 255)) for i in range(1, 17))))
    yield ("dense gray alternation",
           ("pixel", initial, tuple((0, i) for i in range(1, 17)),
            tuple((0, (35 if i % 2 == 0 else 50, 128)) for i in range(32))))


def _trace(kind, table, job):
    keys = []
    if kind == "trip":
        key, limit = job
        for _ in range(limit):
            keys.append(key)
            if table.get(key) is None:
                break
            key = table[key][0]
    else:
        left = 255
        for key in job:
            keys.append(key)
            if table.get(key) is not None:
                left -= (left * table[key][1] + 127) // 255
                if not left:
                    break
    return keys


def _read_counts(case):
    # Compute two logical read budgets directly from the changing paths.
    # Count all cycle visits here, even if arithmetic can skip some.
    kind, initial, jobs, edits = case
    table = dict(initial)
    paths = [_trace(kind, table, job) for job in jobs]
    full = suffix = sum(map(len, paths))
    for key, value in edits:
        if table.get(key) == value:
            continue
        table[key] = value
        for i, path in enumerate(paths):
            if key in path:
                prefix = path.index(key)
                paths[i] = _trace(kind, table, jobs[i])
                assert path[:prefix + 1] == paths[i][:prefix + 1]
                full += len(paths[i])
                suffix += len(paths[i]) - prefix
    return full, suffix


def main(trial_path, challenge_path):
    trial = _load("reference", trial_path)
    rival = _load("challenge", challenge_path)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    held = []
    cases = 0

    def check(case):
        nonlocal cases
        cases += 1
        replies = [method(case) for method in methods]
        baseline = replies[0]
        assert len(baseline) == len(case[3]) + 1
        assert all(len(frame) == len(case[2]) for frame in baseline)
        for method, reply in zip(methods, replies):
            if not _equal(reply, baseline):
                raise AssertionError((cases, method.__name__, case, reply, baseline))
        return replies

    for seed in (1, 2):
        for name, case in trial.cases(seed).items():
            held.append((case, check(case)))
            if name in ("second", "third"):
                print(seed, name, "whole and suffix reads", _read_counts(case))
    for name, case in _stress():
        held.append((case, check(case)))
        if case[0] == "trip":
            print(name, "whole and suffix reads", _read_counts(case))
    for case in _examples():
        check(case)
    for case in _short_streams():
        check(case)
    for case, replies in reversed(held):
        expected = trial.direct(case)
        assert all(_equal(reply, expected) for reply in replies)
        assert _equal(improved(case), expected)
    print(cases, "cases passed for all five methods,", len(held), "retained batches rechecked")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected the original module and the challenge module.")
    main(*sys.argv[1:])
