"""Check full histories against independent reference reports and both controls."""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from improved import improved


def load_source(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(kind, rows):
    n = len(rows)
    if kind == "travel":
        # A simple route has at most n - 1 steps. Relax all outgoing choices.
        infinity = 1 + sum(max(row) for row in rows)
        d = [0] + [infinity] * (n - 1)
        for _ in range(n - 1):
            same = True
            for i in range(1, n):
                a, b, c = rows[i]
                best = min(a + d[i - 1], b + d[(i + 1) % n], c + d[(i - 3) % n])
                if best < d[i]:
                    d[i] = best
                    same = False
            if same:
                break
        return tuple(d)
    if kind == "profile":
        if not n:
            return ()
        i = 0
        found = [(i, rows[i])]
        while i < n - 1:
            # Farthest point with maximum slope from the current vertex.
            j = i + 1
            for k in range(i + 2, n):
                if (rows[k] - rows[i]) * (j - i) >= (rows[j] - rows[i]) * (k - i):
                    j = k
            i = j
            found.append((i, rows[i]))
        return tuple(found)
    if kind == "wrap":
        breaks = []
        start = 0
        while start < n:
            end = start + 1
            while end < n and sum(rows[start:end + 1]) + end - start <= 72:
                end += 1
            breaks.append(end)
            start = end
        return tuple(breaks)
    if kind == "rank":
        return tuple(sorted(range(n), key=lambda i: (rows[i], i)))
    raise AssertionError(kind)


def oracle(payload):
    kind, initial, batches = payload
    rows = list(initial)
    reports = [reference(kind, rows)]
    for edits in batches:
        for i, v in edits:
            rows[i] = v
        reports.append(reference(kind, rows))
    return tuple(reports)


def same_types(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same_types(x, y) for x, y in zip(a, b))
    return True


def edge_cases():
    for kind in ("profile", "rank", "wrap"):
        yield kind, (), ((), ())
        yield kind, (1,), ((), ((0, 2), (-1, 1)), ((-1, 3),))
    yield "travel", ((9, 1, 0),), (((-1, (0, 0, 0)),), ())
    yield "travel", ((0, 0, 0), (5, 6, 3)), (((-1, (2, 0, 1)),),)
    # A zero-cost pair loses its only free exit. The old Bellman equations
    # still balance at both vertices, but neither tight step reaches zero.
    yield "travel", ((0, 0, 0), (0, 0, 9), (0, 5, 9)), (
        ((1, (8, 0, 9)),), ((-2, (8, 9, 0)),), ((2, (0, 0, 0)),), ())
    # Both express edges across the cut are needed by a zero-cost path
    # starting at 1. The two passes after the first are both necessary.
    cheap = {1: 2, 8: 2, 5: 2, 2: 2, 9: 2, 6: 2, 3: 2}
    ring = tuple(tuple(0 if cheap.get(i) == j else 9 for j in range(3))
                 for i in range(10))
    yield "travel", ring, (((2, (9, 9, 7)),), ((-8, ring[2]),))
    # Several local increases and decreases, with a propagated change
    # across the 0 boundary and a long corridor that exhausts the budget.
    n = 128
    ring = tuple((1, 1, 10**20) for _ in range(n))
    yield "travel", ring, (
        ((63, (2, 1, 400)),), ((63, ring[63]),),
        ((-1, (2, 2, 300)),), ((1, (13, 1, 400)), (3, (2, 4, 1))),
        ((-127, ring[1]), (1, ring[1]), (3, ring[3])), ())
    huge = 10**70
    yield "profile", (5, 4, 3, 2, 1, 0), (
        ((0, -huge), (-1, -huge)), ((3, huge),), ((3, -huge), (2, huge)),
        ((0, huge), (-6, 5)), ((1, 4), (2, 3), (3, 2), (-1, 0)))
    # Dense upper chain with separated holes, adjacent holes and a lift
    # that hides one of the lowered supports.
    curve = tuple(-i*i for i in range(n))
    yield "profile", curve, (
        ((4, -10000), (6, -10000), (9, -10000), (10, -10000), (-1, -99999)),
        ((34, -10000), (35, -1200), (36, -3500), (90, -7000)),
        ((2, 999), (5, 1400), (91, -9000), (12, 10)),
        ((-n, huge), (0, 0), (-1, -huge), (1, 1)), ())
    yield "profile", (0,) * n, (
        ((24, 132), (27, 143)), ((-101, 1000), (27, 0), (0, -6)), ())
    ridge = tuple(-(i // 8)**2 if i % 8 == 0 else -10**9 for i in range(257))
    yield "profile", ridge, (
        ((16, -10**9), (240, -10**9), (128, -255)),
        ((16, -4), (240, -900), (128, -256)))
    # Single-word lines disappear, an old dense line splits repeatedly,
    # and aliasing writes can cancel before the batch is published.
    words = (72, 72, 1, 70, 2, 69, 1, 1, 72) + (1,) * 180 + (72, 1)
    yield "wrap", words, (
        ((1, 1), (3, 1), (5, 1), (8, 1)), ((0, 1), (-2, 1)),
        tuple((i, 72) for i in range(8, 21)), ((1, 72), (1 - len(words), 1)),
        tuple((i, 1) for i in range(8, 21)), ((0, 72), (-1, 72)), ())
    # A full-width replacement moves the first break on each provisional
    # edit. The committed state is identical to the original.
    yield "wrap", (1,) * 720, (
        tuple((i, 72) if j == 0 else (i - 720, 1) for i in range(4) for j in range(2)),
        ((2, 72), (30, 72), (715, 72)), ((2, 1), (715, 1)), ())
    yield "rank", (0,) * 256, (
        tuple((i, -1) for i in range(90, 103)),
        tuple((i, 1) for i in range(101, 90, -1)),
        ((-1, -huge), (0, huge), (1, -huge), (-256, 0)),
        tuple((i, 0) for i in range(256)), ((0, 3), (0, 0)), ())
    yield "rank", tuple(range(256)), (
        tuple((i, i - 100) for i in range(10)),
        tuple((i, 20 - i) for i in range(10)),
        tuple((i, 20) for i in range(20, 10, -1)),
        ((1, -3), (2, -3), (-255, -4), (4, 5), (5, 4), (6, 4)), ())


def exhaustive():
    # Each tiny state is an initial condition for a sequence of edits.
    for kind, domain, length in (("wrap", (1, 35, 36, 72), 4),
                                 ("rank", (-1, 0, 1), 4),
                                 ("profile", (-1, 0, 1), 4)):
        for start in product(domain, repeat=length):
            edits = tuple(((i, v),) for i in range(length) for v in domain)
            yield kind, start, edits
    costs = tuple(product((0, 1), repeat=3))
    for rows in product(costs, repeat=3):
        yield "travel", ((0, 0, 0),) + rows, (
            ((1, rows[2]), (3, rows[0])), ((2, (0, 0, 0)),), ((-3, (1, 1, 1)),))


def mixed(seed):
    rng = Random(seed)
    for kind in ("travel", "wrap", "rank", "profile"):
        def value():
            if kind == "travel":
                return tuple(rng.randrange(7) for _ in range(3))
            if kind == "wrap":
                return rng.choice((1, 1, 1, 2, 35, 36, 72, rng.randrange(1, 73)))
            return rng.randrange(-15, 16)

        for n in (3, 5, 11, 41, 120, 289):
            rows = tuple(value() for _ in range(n))
            batches = []
            for _ in range(24):
                b = rng.choice((1, 2, 3, 5, 7, 12, n // 3, n + 1))
                batches.append(tuple((rng.randrange(-n, n), value()) for _ in range(b)))
            yield kind, rows, tuple(batches)


def corridors(seed):
    """Use long positive routes and zero-cost ties with localized revisions."""
    rng = Random(seed)
    for n in (7, 10, 39, 97):
        for minimum in (0, 1):
            def fares():
                return tuple(minimum + rng.randrange(4) for _ in range(3))

            rows = tuple(fares() for _ in range(n))
            batches = []
            for _ in range(36):
                i = rng.randrange(1, n)
                j = rng.randrange(1, n)
                batch = ((i, fares()), (j - n, fares()))
                if rng.randrange(3) == 0:
                    batch += ((i - n, rows[i]),)
                batches.append(batch)
            yield "travel", rows, tuple(batches)


def main(original, rival):
    trial = load_source("trial", original)
    challenge = load_source("competitor", rival)
    methods = (trial.direct, trial.strong, trial.optimized, challenge.competitor, improved)
    totals = failures = replies = 0
    saved = []
    for group, jobs in (("visible", (p for s in (1, 2) for p in trial.cases(s).values())),
                        ("edges", edge_cases()), ("enumerated", exhaustive()),
                        ("mixed 1", mixed(1)), ("mixed 2", mixed(2)),
                        ("corridors 1", corridors(1)), ("corridors 2", corridors(2))):
        count = 0
        for job in jobs:
            expected = oracle(job)
            copy = deepcopy(job)
            for fn in methods:
                try:
                    result = fn(job)
                    if result != expected or not same_types(result, expected):
                        pos = next((i for i, (a, b) in enumerate(zip(result, expected))
                                    if a != b or not same_types(a, b)), len(expected))
                        raise AssertionError(("report", pos))
                    if job != copy:
                        raise AssertionError("changed input")
                    if group in ("visible", "edges"):
                        saved.append((result, expected))
                        prefix = job[:2] + (job[2][:2],)
                        partial = fn(prefix)
                        assert partial == expected[:3] and same_types(partial, expected[:3])
                except Exception as err:
                    failures += 1
                    print("FAIL", fn.__name__, group, count, job[0], repr(err))
            totals += 1
            replies += len(expected)
            count += 1
        print(group, count, "jobs")
    for result, expected in saved:
        assert result == expected and same_types(result, expected)
    print(totals, "jobs,", replies, "reports per method,", failures, "failures")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected trial.py and competitor.py as arguments")
    main(*sys.argv[1:])
