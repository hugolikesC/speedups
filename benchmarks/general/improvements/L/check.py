"""Check complete online replies and measure structural work without timing."""

from bisect import bisect_right
from importlib import util
from math import isqrt
import sys

from improved import improved, _compile, _dense, _stride


def load(name, path):
    spec = util.spec_from_file_location(name, path)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Once:
    """Only the batch length and one forward iteration are available."""

    def __init__(self, points):
        self.points = points
        self.used = False
        self.count = 0

    def __len__(self):
        return len(self.points)

    def __iter__(self):
        assert not self.used
        self.used = True
        for x in self.points:
            self.count += 1
            yield x


def exact(reply, expected, groups):
    assert type(reply) is tuple and len(reply) == len(expected)
    for i, (a, b) in enumerate(zip(reply, expected)):
        assert type(a) is tuple and len(a) == groups
        assert all(type(value) is int for value in a)
        assert a == b, (i, a, b)


def check_admission():
    tested = 0
    for a in range(64):
        for r in range(1, 49):
            cuts = {1 + a // k for k in range(1, r + 1)}
            row = (0, a + 1, 0, r + 1, 3, 2)
            for allowance in (len(cuts) - 1, len(cuts)):
                if allowance < 2:
                    continue
                start = [0]
                events, remaining = _compile("cards", (row,), start, allowance)
                assert bool(remaining) == (len(cuts) > allowance)
                if remaining:
                    assert not events and start == [0]
                else:
                    assert len(events) <= allowance and {x for x, _, _ in events} == cuts
                    assert start[0] + sum(d for _, _, d in events) == 5
                tested += 1
    print(tested, "card admission decisions agree with enumerated distinct cuts")


def jobs():
    huge = 10**60
    seeks = (0, 8, 2, 3, 4, 5, 6, -1, 1, 9, -5, huge, -huge, 6, 5, 0)
    for kind in ("load", "kits", "cards", "restock"):
        yield "empty-" + kind, (kind, 3, (), seeks)
    yield "signed-ties", ("load", 5, ((0, -3, 5, 4), (0, 5, 9, 4),
                                        (3, 1, 5, huge), (0, 1, 5, -7)), seeks)
    yield "same-tier", ("kits", 4, ((2, 10, 12, 11, 9, 19, 4),
                                     (0, 2, 9, 2, 5, 9, 0),
                                     (2, 1, huge, 3, 5, 4, 12)), seeks)
    yield "cap-jump", ("cards", 4, ((2, 1, 0, huge, 3, 2), (3, 17, 2, 800, 6, 7),
                                     (0, 19, -1, 1, 7, 30)), seeks * 2)
    yield "constant", ("cards", 2, ((0, huge, 1, 1, 10, 2),), seeks)
    yield "wide-cost", ("restock", 4, ((3, -1, 8, 3, 1 << 34),
                                        (1, 0, 9, 1, 2), (0, 4, 8, 2, 0)), seeks)
    yield "signed-cost", ("restock", 4, ((1, -3, 2, 3, -6), (0, 1, 6, 3, 4)), seeks)
    yield "full-shelf", ("restock", 4, ((3, 8, 8, 2, 5), (1, 5, 4, 1, 2)), seeks)
    yield "carton-boundary", ("restock", 2, ((0, -4, 7, 3, 4), (1, 2, 8, 2, 6)), seeks * 5)
    yield "one-carton", ("restock", 1, ((0, 3, 4, 7, (1 << 32) - 1),), seeks)
    yield "coarse-grid", ("restock", 3, ((0, -huge, huge + 1, huge, 5),
                                         (2, 0, 2 * huge, huge, 9)), seeks)
    yield "coarse-index", ("restock", 3, ((0, -huge, 7 * huge + 1, huge, 5),
                                          (2, 0, 4 * huge, 2 * huge, 9)), seeks)
    yield "absolute-range", ("load", 3, ((1, -huge, huge, 9),), seeks * 3)
    yield "direct-index", ("load", 3, ((1, -3, 0, 11), (1, 0, 3, 7),
                                        (2, 1, 3, 15)), seeks * 3)
    yield "same-cut", ("kits", 3, ((1, 100, 17, 2, 4, 100, 5),), seeks * 2)
    yield "repeat", ("load", 3, tuple((i % 3, 4, 8, i) for i in range(80)), (6,) * 15)
    yield "split-tie", ("load", 7, tuple((i % 5, 0, 6 + i % 4, i + 1)
                                         for i in range(90)), seeks)
    yield "huge-correction", ("restock", 40, ((1, 0, huge, 2, 40),
                                               (2, 0, 3, 2, 1)), seeks)
    for size in range(6):
        yield "tiny-" + str(size), ("cards", 3, ((1, 8, 0, 4, 11, 8),), seeks[:size])
    for kind, rows in (("load", ((0, 1, 7, 4),)), ("kits", ((0, 3, 8, 6, 3, 9, 1),)),
                       ("restock", ((0, 2, 8, 2, 5),))):
        yield "tiny-" + kind, (kind, 2, rows, seeks[:3])

    # Force the quotient count right up to, and just over, the row budget.
    for a in range(50):
        r = isqrt(a)
        for cap in sorted({3, r + 1, r + 2, 19, 10**9}):
            row = (0, a + 1, 0, cap, 5, 3)
            for budget in (2, 5, 10):
                points = tuple(range(-1, 3 * budget - 1))
                yield f"division-{a}-{cap}-{budget}", ("cards", 2, (row,), points)

    # One exceptional row should not force the other rows into the scan.
    normal = tuple((i % 8, 40 + i, i % 3, 3, 11, 8) for i in range(128))
    yield "one-outlier", ("cards", 8, normal + ((0, huge, 0, huge, 20, 8),),
                          tuple(range(1, 129)))
    # More distinct cuts than eager snapshot slots permit. Seek both ways.
    rows = tuple((i % 128, 2 * i, 2 * i + 1, i + 1) for i in range(512))
    points = tuple(range(0, 1024, 8)) + tuple(range(1023, -1, -8))
    yield "wide-vectors", ("load", 128, rows, points)
    # Stretch two distinct cuts without changing the number of events.
    yield "tied-burst", ("load", 32, tuple((i % 32, 17, 31, i) for i in range(512)),
                         tuple(range(512)))
    yield "far-burst", ("load", 32, tuple((i % 32, 17, huge, i) for i in range(512)),
                        tuple(range(512)))


def describe(name, payload):
    kind, groups, rows, points = payload
    if kind == "restock":
        width = max(r[2] for r in rows) - min(r[1] for r in rows)
        updates = sum((limit - stock + pack - 1) // pack
                      for _, stock, limit, pack, _ in rows)
        print(name, "carton updates", updates, "prefix additions", width, "queries", len(points))
        return
    allowance = min(max(2, len(points) // 3), max(16, 131072 // len(rows)))
    events, residual = _compile(kind, rows, [0] * groups, allowance)
    cuts = [c for c, _, _ in events]
    eager = not residual and (len(cuts) + 1) * groups <= 65536 and len(cuts) <= 4 * len(points)
    dense = eager and _dense(cuts[-1] - cuts[0], len(cuts), len(points))
    stride = 1 if eager else _stride(groups, len(cuts), len(points))
    slots = groups * (1 + (len(set(cuts)) if dense else len(cuts) // stride))
    keys = set(points) if residual else {bisect_right(cuts, x) for x in points}
    ranks = [bisect_right(cuts, key) if residual else key for key in keys]
    replay = sum(rank % stride for rank in ranks)
    print(name, "rows", len(rows), "queries", len(points), "events", len(cuts),
          "distinct", len(set(cuts)), "setup vector slots", slots, "replay", replay,
          "residual visits", len(residual) * len(keys))


def main(trial, rival):
    check_admission()
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    errors = []
    checked = 0
    inputs = []
    for seed in (1, 2):
        for payload in trial.cases(seed).values():
            inputs.append((f"seed-{seed}-{payload[0]}", payload))
    for name, payload in inputs + list(jobs()):
        kind, groups, rows, points = payload
        expected = trial.direct(payload)
        exact(expected, expected, groups)
        if name.startswith("seed-") or name in ("one-outlier", "wide-vectors", "tied-burst", "far-burst"):
            describe(name, payload)
        for method in methods:
            try:
                answer = method(payload)
                exact(answer, expected, groups)
                stream = Once(points)
                online = method((kind, groups, rows, stream))
                assert stream.count == len(points)
                exact(online, expected, groups)
                if not name.startswith("division-"):
                    saved.append((answer, expected, groups))
            except Exception as exc:
                errors.append((name, method.__name__, repr(exc)))
        checked += 1
    for answer, expected, groups in saved:
        exact(answer, expected, groups)
    for failure in errors:
        print("Failure", *failure)
    print(checked, "jobs,", len(methods), "methods, tuple and one-pass inputs,",
          len(saved), "saved replies,", len(errors), "failures")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Provide the original and competitor modules in that order.")
    main(load("original", sys.argv[1]), load("rival", sys.argv[2]))
