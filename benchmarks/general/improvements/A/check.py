"""Compare complete traces with two reviewed, trusted Python source modules."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from improved import improved


def _load(name, filename):
    spec = spec_from_file_location(name, filename)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return type(a) is int and a == b


def _examples():
    # Repeated endpoint changes with fixed gap contents.
    heights = (10,) + (0,) * 63 + (100,) + (0,) * 63 + (10,)
    yield "peak", ("profile", None, heights,
                   tuple(((64, y),) for y in range(99, 83, -1)))

    # Every task after the source translates by exactly the same amount.
    edges = tuple((v, u, int(u == v - 1)) for v in range(1, 33) for u in range(v))
    yield "chain", ("schedule", 33, edges,
                    tuple(((0, (1, 0, i)),) for i in range(2, 18)))

    # Only the last of sixteen hidden replacements can matter.
    lines = tuple(b"X" if i in (0, 200) else b"-" for i in range(257))
    edits = (((1, b"X"),),) + tuple(((101, b"-" if i % 2 else b"X"),)
                                    for i in range(16)) + (((1, b"-"),),)
    yield "withdrawn hits", ("search", (b"X", 2), lines, edits)

    # A rising but isolated task makes the bound fail at every later task.
    unrelated = ((1, 0, 1),) + tuple((v, u, 0) for v in range(2, 33)
                                     for u in range(v) if u != 1)
    yield "loose bounds", ("schedule", 33, unrelated,
                           tuple(((0, (1, 0, i)),) for i in range(2, 10)))

    # Each lower peak arrives with a new value in both cached gaps.
    yield "invalidated gaps", ("profile", None, heights,
                               tuple(((64, 99 - i), (40, -i - 1), (99, i % 2 + 1))
                                     for i in range(12)))
    inserts = tuple((i, b"q") for i in reversed(range(48)))
    dropped = tuple((i, b"") for i in range(48))
    yield "bulk turnover", ("search", (b"q", 16), (b"",) * 48 + (b"q",) * 48,
                            (inserts, dropped) * 5)


def _edges():
    yield "profile", None, (), ((),)
    yield "profile", None, (4,), (((0, -2), (0, 9)), (), ((0, -5),))
    yield "profile", None, (5, 5), (((0, 8), (1, 0)), ((0, 0), (1, 0)))
    e = 10 ** 70
    yield "profile", None, (e, 2*e, 3*e, 4*e, 5*e), (
        ((1, 2*e + 1), (3, 4*e + 1)), ((4, -e), (0, -e), (2, 3*e + 2)),
        ((4, 5*e), (3, 4*e), (2, 3*e), (0, e), (1, 2*e)))
    yield "profile", None, (0, -1, 4, 2, 8, 0, 3, -1, 0), (
        ((1, 0), (4, 7)), ((4, -10), (2, -10), (6, -10), (5, 6), (1, 7)),
        ((0, 10), (8, 10)), ((5, -1), (0, -1), (8, -1)))
    arc = tuple(2000 if i in (0, 50) else -(i - 27) ** 2 for i in range(51))
    yield "profile", None, arc, (((0, 100),), ((50, 50),), ((0, -140), (50, -30)),
                                 ((2, 50), (21, -310), (38, 100), (45, 125)))
    yield "schedule", 0, (), ((),)
    yield "schedule", 9, (), ((), (), ())
    yield "schedule", 7, ((2, 0, 0), (2, 0, 0), (4, 1, 5), (4, 2, 5), (6, 4, 1)), (
        ((3, (4, 0, 0)),), ((2, (4, 2, 8)), (3, (4, 1, 12)), (3, (4, 2, 2))),
        ((0, (2, 1, e)), (4, (6, 0, e)), (2, (4, 1, 0))),
        ((2, (4, 2, e)), (0, (2, 0, 0)), (2, (4, 0, 0))), ())
    yield "search", (b"", 0), (), ((),)
    yield "search", (b"a", 0), (b"a",), (((0, b"x"),), ())
    yield "search", (b"", 5), (b"", b"\x00"), (((1, b""),),)
    yield "search", (b"\0z", 1000), (b"", b"abc", b"z"), (
        ((1, b"xxx\0z\0z"), (2, b"\xff\0z")), ((2, b""), (1, b"\0z")), ())
    yield "search", (b"h", 1), (b"", b"", b"h", b"", b"h", b"", b"h"), (
        ((1, b"h"), (0, b"h"), (4, b""), (5, b"hh")),
        ((1, b""), (2, b"abcdh"), (3, b"h"), (5, b" h")),
        ((0, b""), (0, b"h"), (0, b""), (2, b"\0h")),
        ((2, b""), (3, b""), (4, b""), (6, b"")), ((5, b""),))


def _random_jobs(seed):
    rng = Random(seed)
    for _ in range(20):
        n = rng.randrange(1, 49)
        values = tuple(rng.randrange(-10, 11) for _ in range(n))
        batches = tuple(tuple((rng.randrange(n), rng.randrange(-14, 15))
                              for _ in range(rng.randrange(10))) for _ in range(12))
        yield "profile", None, values, batches

        count = rng.randrange(2, 17)
        dest = sorted(rng.randrange(1, count) for _ in range(rng.randrange(1, 44)))
        edges = tuple((v, rng.randrange(v), rng.randrange(6)) for v in dest)
        batches = []
        for _ in range(14):
            batch = []
            for _ in range(rng.randrange(12)):
                i = rng.randrange(len(edges))
                v = dest[i]
                batch.append((i, (v, rng.randrange(v), rng.randrange(9))))
            batches.append(tuple(batch))
        yield "schedule", count, edges, tuple(batches)

        choices = (b"", b"no", b"ab", b"\0ab", b" aab", b"ab ab", b"abc", b"ba")
        lines = tuple(rng.choice(choices) for _ in range(n))
        limit = rng.randrange(1, 1 + n // 3 + 1)
        batches = tuple(tuple((rng.randrange(n), rng.choice(choices))
                              for _ in range(rng.randrange(9))) for _ in range(15))
        yield "search", (b"ab", limit), lines, batches


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected the original module and the independent module")
    base = _load("original", sys.argv[1])
    rival = _load("rival", sys.argv[2])
    methods = (base.direct, base.strong, base.optimized, rival.competitor, improved)
    jobs = []
    for seed in (1, 2):
        for name, job in base.cases(seed).items():
            jobs.append((f"visible {seed} {name}", job))
        for j, job in enumerate(_random_jobs(seed)):
            jobs.append((f"random {seed} {j}", job))
    jobs.extend(_examples())
    jobs.extend((f"edge {j}", job) for j, job in enumerate(_edges()))
    failures = []
    total = 0
    saved = []
    for name, job in jobs:
        original = repr(job)
        answers = {}
        for run in methods:
            try:
                value = run(job)
                if type(value) is not tuple or len(value) != len(job[3]) + 1:
                    failures.append((name, run.__name__, "outer type or length"))
                answers[run.__name__] = value
            except Exception as exc:
                failures.append((name, run.__name__, repr(exc)))
            if repr(job) != original:
                failures.append((name, run.__name__, "input changed"))
        if "direct" not in answers:
            continue
        expected = answers["direct"]
        total += len(expected)
        for key, reply in answers.items():
            if not _same(reply, expected):
                failures.append((name, job[0], key, "reply mismatch"))
        if "improved" in answers:
            saved.append((name, answers["improved"], expected))
        if not name.startswith(("random", "edge")):
            print(name, job[0], "replies", len(expected), "distinct", len(set(expected)))
    for name, reply, expected in saved:
        if not _same(reply, expected):
            failures.append((name, "retained reply changed"))
    print("jobs", len(jobs), "replies per method", total, "failures", len(failures))
    if failures:
        for problem in failures:
            print(problem)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
