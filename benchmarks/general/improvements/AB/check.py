"""Compare complete replies using two reviewed implementations and a small oracle."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from improved import _Index, improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, (tuple, list)):
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def oracle(job):
    kind, labels, rows, queries = job
    keys = list(labels)
    out = []
    for edits, label, arg in queries:
        for i, key in edits:
            keys[i] = key
        chosen = [row for key, row in zip(keys, rows) if key == label]
        if kind == "notify":
            out.append(tuple(user for user, mask in chosen if arg & mask))
        elif kind == "dispatch":
            x, y = arg
            winner = min(((abs(x - u) + abs(y - v), j, car)
                          for j, (car, u, v) in enumerate(chosen)), default=None)
            out.append(None if winner is None else (winner[0], winner[2]))
        else:
            total = 0
            picks = []
            for lot, size in chosen:
                if total < arg:
                    picks.append((lot, min(size, arg - total)))
                total += size
            out.append((tuple(picks), max(0, arg - total)))
    return tuple(out)


def edges():
    for kind, arg in (("notify", 1), ("fill", 2), ("dispatch", (0, 0))):
        yield "empty-" + kind, (kind, (), (), (((), 8, arg), ((), 8, arg)))
    yield "no requests", ("notify", (1,), ((3, 1),), ())
    yield "FIFO prefix", (
        "fill", (7, 9, 7, 7, 9, 7), ((8, 3), (8, 1), (0, 3), (4, 2), (3, 7), (5, 2)),
        (((), 7, 3), (((1, 7), (5, 9)), 7, 3), ((), 7, 4),
         (((1, 9), (1, 7), (1, 9)), 7, 4), (((0, 9), (4, 7)), 7, 4),
         (((0, 7),), 7, 30), (((0, 9), (2, 9), (3, 9), (4, 9)), 7, 30),
         (((5, 7), (5, 7)), 7, 30), ((), 7, 2)))
    yield "zero and nonzero ties", (
        "dispatch", (3, 1, 3, 3, 1),
        ((88, 1, 0), (99, 0, 0), (17, -1, 0), (12, 1, 0), (1, 0, 0)),
        (((), 3, (1, 0)), (((1, 3),), 3, (1, 0)), (((0, 1),), 3, (1, 0)),
         (((4, 3), (3, 1)), 3, (0, 0)), (((4, 1), (1, 1), (0, 3)), 3, (0, 0)),
         (((0, 1), (2, 1)), 3, (0, 0)), (((4, 3),), 3, (0, 0))))
    wide = 1 << 105
    yield "wide signed", (
        "notify", (-wide, wide, 0, wide), ((1, 5), (2, 4), (2, 1), (2, 4)),
        (((), wide, 0), ((), wide, 4), (((0, wide), (2, wide)), wide, 5),
         (((1, 17), (3, 17), (3, -wide)), -wide, 4), ((), 17, 4),
         (((0, 17),), 17, 4), ((), 17, 4)))
    yield "projection fallback", (
        "notify", (0, -wide - 1, 255), ((3, 0), (2, 7), (2, 8)),
        (((), 255, 8), (((1, 255),), 255, 8), (((2, wide + 255),), 255, 8)))
    yield "early quote", (
        "fill", (7,) + (9,) * 1023, ((5, 5),) * 1024, (((), 7, 2),))
    yield "short after full", (
        "fill", (7, 7, 9), ((9, 4), (8, 2), (7, 3)),
        (((), 7, 20), ((), 7, 1), (((1, 9),), 7, 1),
         (((2, 7),), 7, 1), (((0, 9),), 7, 1), ((), 7, 20)))
    yield "aligned", (
        "notify", tuple(i << 8 for i in range(512)), tuple((i, 1) for i in range(512)),
        tuple(((), i << 8, 1) for i in range(32)))
    yield "dense front edits", (
        "notify", (0,) * 96, tuple((i % 7, 1 << (i % 3)) for i in range(96)),
        tuple((((i % 5, (i // 5) % 2),), 0, 1 + i % 7) for i in range(75)))
    # A long quote needs the unvisited tail just as the full index is built.
    cold = tuple(((), k << 8, 1) for k in range(1, 9))
    yield "finish during quote", (
        "fill", (0,) * 96, tuple((i, 1) for i in range(96)),
        (((), 0, 1),) + cold + ((((2, 512), (95, 512)), 0, 100), ((), 512, 2)))
    for kind, arg, row in (("notify", 1, (4, 1)), ("fill", 1, (5, 1)),
                           ("dispatch", (0, 0), (7, 0, 0))):
        # Every cold miss collides. Later edits touch both old and new groups.
        queries = [((), 0, arg)]
        queries.extend(((), k << 8, arg) for k in range(1, 19))
        queries.extend([(((0, 512),), 0, arg), (((1, 768),), 512, arg),
                        (((0, 0), (1, 0)), 512, arg), (((2, 111),), 111, arg),
                        (((2, 0),), 111, arg), ((), 0, arg)])
        yield "promotion-" + kind, (kind, (0,) * 96, (row,) * 96, tuple(queries))


def mixed(seed):
    rng = Random(seed)
    labels = (0, 7, -7, 8, 263, -249, 1 << 92, -(1 << 90), *range(10, 26))
    for kind in ("notify", "fill", "dispatch"):
        for n in (1, 11, 33, 97):
            initial = tuple(rng.choice(labels[:5]) for _ in range(n))
            rows = []
            for i in range(n):
                if kind == "dispatch":
                    rows.append((n - i, rng.randrange(4), rng.randrange(4)))
                else:
                    rows.append((i % 5, rng.randrange(1, 9)))
            queries = []
            for t in range(60):
                edits = tuple((rng.randrange(n), rng.choice(labels))
                              for _ in range(rng.randrange(6)))
                target = rng.choice(labels)
                if kind == "dispatch":
                    arg = (rng.randrange(5), rng.randrange(5))
                elif kind == "notify":
                    arg = rng.randrange(16)
                else:
                    arg = rng.randrange(1, 39)
                if queries and t % 4 == 0:
                    _, target, arg = queries[-1]
                queries.append((edits, target, arg))
            yield f"mix-{seed}-{kind}-{n}", (kind, initial, tuple(rows), tuple(queries))


def invariants():
    # Check actual coverage and promotion without measuring elapsed time.
    from improved import _Group, _answer
    index = _Index((7,) + (9,) * 1023, False)
    group = index.groups[7] = _Group()
    assert next(index.stream(group, 7)) == 0
    assert group.end == 1 and index.tags is None and not index.owned
    index.edit(1, 7)
    assert group.pos == [0] and list(index.stream(group, 7)) == [0, 1]

    index = _Index(tuple(i << 8 for i in range(512)), True)
    for i in range(32):
        group = index.groups[i << 8] = _Group()
        assert list(index.stream(group, i << 8)) == [i]
    assert index.shift == 8 and index.credit == 256 * 512 - 32 * (512 + 128)
    assert sum(index.tags.count(i) for i in range(32)) == 64

    index = _Index((0,) * 96, False)
    group = index.groups[0] = _Group()
    assert next(index.stream(group, 0)) == 0
    stages = set()
    for k in range(1, 19):
        if index.full:
            break
        group = index.groups[k << 8] = _Group()
        assert list(index.stream(group, k << 8)) == []
        stages.add((index.tags is not None, index.full))
    assert stages == {(False, False), (True, False), (False, True)}
    assert index.groups[0].pos == list(range(96))
    for i, key in ((0, 1), (95, 1), (1, 512), (0, 512), (95, 0)):
        index.edit(i, key)
        for target in set(index.keys) | set(index.groups):
            g = index.groups[target]
            assert g.end == 96
            assert g.pos == [j for j, x in enumerate(index.keys) if x == target]

    # A short answer can remain valid even after the entire index exists.
    group = index.groups[0]
    reply, boundary = _answer("fill", ((5, 1),) * 96, group.pos, 1, 96)
    assert boundary == 3
    saved = group.last = (1, reply, boundary)
    index.edit(boundary, 6)
    assert group.last is saved
    index.edit(boundary - 1, 6)
    assert group.last is None


def negative_subscript(methods):
    """Separate Python indexing diagnostic beyond canonical positions 0..n-1."""
    job = ("notify", (0, 0), ((1, 1), (2, 1)),
           (((), 0, 1), (((-1, 1),), 0, 1)))
    expected = oracle(job)
    for method in methods:
        got = method(job)
        if not exact(got, expected):
            print("Negative subscript diagnostic", method.__name__, got, "expected", expected)
            assert method not in (methods[0], improved)


def main():
    if len(argv) != 3:
        raise SystemExit("Expected trial.py and competitor.py")
    trial = load("trial", argv[1])
    rival = load("competitor", argv[2])
    methods = trial.direct, trial.strong, trial.optimized, rival.competitor, improved
    jobs = list(edges())
    for seed in (1, 2):
        jobs.extend((f"visible-{seed}-{name}", job) for name, job in trial.cases(seed).items())
        jobs.extend(mixed(seed))
    failures = []
    for name, job in jobs:
        expected = oracle(job)
        for method in methods:
            given = deepcopy(job)
            try:
                got = method(given)
                if not exact(expected, got):
                    failures.append((name, method.__name__, "reply", expected, got))
                if not exact(job, given):
                    failures.append((name, method.__name__, "input mutation"))
            except Exception as exc:
                failures.append((name, method.__name__, repr(exc)))
    if failures:
        raise AssertionError(failures)
    invariants()
    print(len(jobs), "jobs,", sum(len(job[3]) for _, job in jobs),
          "replies per method,", len(methods), "methods. Invariants passed.")
    negative_subscript(methods)


if __name__ == "__main__":
    main()
