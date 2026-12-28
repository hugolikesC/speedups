"""Run python3 -B check.py path/to/trial.py with a trusted trial module."""

from bisect import bisect_right
from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate, product
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(kind, rows):
    n = len(rows)
    if kind == "profile":
        # From the current vertex, take the steepest outgoing chord.
        out = []
        i = 0
        while i < n:
            out.append((i, rows[i]))
            best = i + 1
            for j in range(i + 2, n):
                if (rows[j] - rows[i]) * (best - i) >= (rows[best] - rows[i]) * (j - i):
                    best = j
            i = best
        return tuple(out)
    if kind == "travel":
        # Relax all arcs repeatedly, independent of the order used in the solver.
        d = [0] + [1 + sum(row[0] for row in rows)] * (n - 1)
        for _ in range(n - 1):
            changed = False
            for i in range(1, n):
                a, b, c = rows[i]
                v = min(a + d[i - 1], b + d[(i + 1) % n], c + d[(i - 3) % n])
                if v < d[i]:
                    d[i] = v
                    changed = True
            if not changed:
                break
        return tuple(d)
    if kind == "wrap":
        prefix = list(accumulate((w + 1 for w in rows), initial=0))
        out = []
        start = 0
        while start < n:
            start = bisect_right(prefix, prefix[start] + 73) - 1
            out.append(start)
        return tuple(out)
    return tuple(i for _, i in sorted((v, i) for i, v in enumerate(rows)))


def expected(payload):
    kind, initial, batches = payload
    rows = list(initial)
    history = [reference(kind, rows)]
    for edits in batches:
        for i, value in edits:
            rows[i] = value
        history.append(reference(kind, rows))
    return tuple(history)


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def verify(payload, methods):
    want = expected(payload)
    for method in methods:
        got = method(payload)
        if not exact(got, want):
            raise AssertionError((method.__name__, payload, got, want))
    return want


def finite(solve):
    count = 0
    # All binary cost assignments outside the depot on rings of size 1 to 5.
    costs = tuple(product((0, 1), repeat=3))
    for size in range(1, 6):
        for tail in product(costs, repeat=size - 1):
            verify(("travel", ((0, 0, 0),) + tail, ()), (solve,))
            count += 1
    # Every single-site replacement and its inverse, including index aliases.
    for kind, alphabet in (("wrap", (1, 35, 36, 37, 72)),
                           ("profile", (-1, 0, 1)), ("rank", (-1, 0, 1))):
        for data in product(alphabet, repeat=4):
            edits = []
            for i in range(4):
                for x in alphabet:
                    edits.extend((((i, x),), ((i - 4, data[i]),)))
            verify((kind, data, tuple(edits)), (solve,))
            count += 1
    return count


def examples():
    for kind in ("profile", "wrap", "rank"):
        yield kind, (), ((), ())
    # Two equal stale labels on a zero-cost cycle lose both free exits.
    yield "travel", ((0, 0, 0), (0, 0, 9), (0, 0, 9)), (
        ((1, (7, 0, 9)), (-1, (0, 7, 9))), ((-2, (1, 0, 9)),))
    # Reaching zero for free from 1 needs both wrapping express arcs
    # and the turn 6 -> 7 -> 4. It takes all three correction sweeps.
    ring = [(9, 9, 0)] * 10
    ring[4], ring[6] = (0, 9, 9), (9, 0, 9)
    yield "travel", tuple(ring), (((-4, (9, 2, 9)),), ((6, (9, 0, 9)),))
    yield "wrap", (35, 37, 35), (((1, 36),), ((-2, 72), (1, 37)))
    yield "wrap", (35, 35, 1), (((0, 36), (1, 36)),)
    yield "wrap", (35, 36, 72, 1), (((0, 36),), ((-4, 35),))
    yield "wrap", (1, 72, 1) * 16, (((1, 1),), ((1, 72),), ((1, 1), (-47, 72)))
    yield "profile", (8, 3, 8, 8, 3, 8), (((0, 1), (-1, 1)), ((2, -2), (3, -2)))
    yield "profile", tuple(i << 170 for i in range(24)), (
        ((1, 1 << 190), (-2, 1 << 191)), ((1, 0), (-2, -3)))
    yield "rank", (0,) * 64, (((2, 1 << 180), (7, -1)), ((7, 1), (-57, 0), (2, 0)))


def generated(rng):
    for kind in ("profile", "travel", "wrap", "rank"):
        def value():
            if kind == "travel":
                return tuple(rng.randrange(9) for _ in range(3))
            if kind == "wrap":
                return rng.choice((1, 35, 36, 37, 72, rng.randint(1, 72)))
            return rng.randrange(-9, 10)

        for n in (1, 2, 3, 4, 7, 16, 39, 86):
            for _ in range(4):
                rows = tuple(value() for _ in range(n))
                batches = tuple(tuple((rng.randrange(-n, n), value())
                                      for _ in range(rng.choice((0, 1, 1, 2, 3, 12))))
                                for _ in range(18))
                yield kind, rows, batches


def main(path):
    candidate = load("challenger", Path(__file__).with_name("competitor.py"))
    target = load("subject", path)
    solve = candidate.competitor
    methods = (target.direct, target.strong, target.optimized, solve)
    saved = []
    extras = 0
    for payload in examples():
        verify(payload, methods)
        extras += 1
    for seed in (1, 2):
        for name, payload in target.cases(seed).items():
            snapshot = repr(payload)
            want = verify(payload, methods)
            for k in range(len(want)):
                prefix = payload[:2] + (payload[2][:k],)
                assert exact(solve(prefix), want[:k + 1])
            assert repr(payload) == snapshot
            saved.append((solve(payload), want))
            print("seed", seed, name, len(want), "complete reports")
        for payload in generated(Random(seed)):
            verify(payload, methods)
            extras += 1
    print("Additional four-way histories", extras)
    print("Finite histories against the independent oracle", finite(solve))
    assert all(exact(reply, want) for reply, want in saved)
    print("Saved histories rechecked", len(saved))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Use python3 -B check.py PATH_TO_TRIAL_PY with assertions enabled")
    main(sys.argv[1])
