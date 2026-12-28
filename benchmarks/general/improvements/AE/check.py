"""Compare complete replies and count constraint visits on fresh tables."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from operator import length_hint
import sys

from improved import improved


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _oracle(kind, rows):
    def valid(q, item):
        if kind == "stock":
            stock, held, units = item
            return q * units <= stock - held
        if kind == "meeting":
            return min(q[1], item[1]) <= max(q[0], item[0])
        x, y, r = q
        a, b, size = item
        dx, dy, gap = a - x, b - y, r + size
        return dx * dx + dy * dy >= gap * gap

    return tuple(all(valid(q, item) for item in table) for _, q, table in rows)


class _Scan:
    def __init__(self, entries, counter):
        self.entries = entries
        self.counter = counter

    def __iter__(self):
        return self

    def __length_hint__(self):
        return length_hint(self.entries)

    def __next__(self):
        item = next(self.entries)
        self.counter[0] += 1
        return item


class _Counted(tuple):
    def __iter__(self):
        return _Scan(super().__iter__(), self.counter)

    def __getitem__(self, index):
        item = super().__getitem__(index)
        self.counter[0] += 1
        return item


def _visits(fn, payload, expected):
    # These jobs always supply fresh tables. Keep the tuple iterator hint.
    kind, rows = payload
    assert len({id(table) for _, _, table in rows}) == len(rows)
    counter = [0]
    job = []
    for group, q, table in rows:
        proxy = _Counted(table)
        proxy.counter = counter
        job.append((group, q, proxy))
    _verify(fn((kind, tuple(job))), expected)
    return counter[0]


def _verify(actual, expected):
    if type(actual) is not tuple or not all(type(x) is bool for x in actual):
        raise AssertionError(f"wrong reply type {actual!r}")
    if actual != expected:
        for i, (a, b) in enumerate(zip(actual, expected)):
            if a != b:
                raise AssertionError(f"row {i} returned {a!r}, expected {b!r}")
        raise AssertionError(f"reply length {len(actual)}, expected {len(expected)}")


def _examples():
    for kind, query in (("stock", 0), ("meeting", (1, 2)), ("fixture", (0, 0, 0))):
        yield "empty job", (kind, ())
        yield "empty tables", (kind, ((0, query, ()),) * 4)

    huge = 1 << 160
    goods = ((8, 2, 2), (100, 100, 0), (huge, 2, 19))
    yield "capacity and replacement", ("stock", tuple(
        (g, q, table)
        for table in (goods, ((3, 3, 0),), ((0, 1, 0),), goods, ([5, 0, 2],))
        for q in (0, 1, 2, 3, 4, huge, 2)
        for g in (7, -1, huge + 7)))
    times = ((40, 60), (0, 8), (-4, 1), (8, 10), (41, 47))
    yield "touch and cross gaps", ("meeting", tuple(
        (0, (t, t + d), times)
        for t in (10, 11, 10, 39, 40, 60, 61, -20, -9, -8, 15, 50)
        for d in (1, 2, 4, 30, 31)))
    pins = ((3, 4, 2), (-7, 0, 1), (0, -5, 0), (huge, 1, 2))
    yield "integer disk boundaries", ("fixture", tuple(
        (9, pt, pins) for pt in product(range(-3, 4), range(-4, 5), range(6))))
    yield "zero and large radii", ("fixture", tuple(
        (0, (x, 0, r), table)
        for table in (((0, 0, 0),), ((huge, 0, huge - 1),), ((-huge, 0, huge),))
        for x in (0, 0, 1, 2, -1, -huge)
        for r in (0, 1, 2, huge)))
    yield "noninteger and mutable", ("fixture", tuple(
        (1, (x, 0, 0.5), table)
        for table in (((1.5, 0, 0.25),), ([4, 0, 3],), ((2, 0, 1),))
        for x in (0, 0.25, 0.75, 1, 2, 3, 4)))
    yield "mutable intervals", ("meeting", tuple(
        (1, (a, a + 1), table)
        for table in (([10, 11],), ((10.5, 12.5),))
        for a in (2, 3, 9, 10, 12, 13)))
    yield "interleaved layouts", ("stock", tuple(
        (g, 1, tuple((int(i != stop), 0, 1) for i in range(n)))
        for g in (0, 8, -8, 0, 8, -8, 0, -8)
        for n, stop in ((20, 19), (7, 6), (1, 0), (12, 6), (0, -1), (15, 6))))
    yield "eviction and recovery", ("meeting", tuple(
        (8 * g, (0, 2), tuple((i + 5, i + 6) for i in range(g % 9)) + ((1, 2),))
        for g in tuple(range(40)) * 2))

    for kind, table, queries in (
        ("stock", tuple((120 + i, i, 2) for i in range(64)), range(32)),
        ("meeting", tuple((3*i, 3*i + 1) for i in range(64)),
         ((200 + i, 205 + i) for i in range(32))),
        ("fixture", tuple((80 + i, i, 3) for i in range(64)),
         ((i, -i, 2 + i % 4) for i in range(32))),
    ):
        yield "shared accepting table", (kind, tuple((0, q, table) for q in queries))

    table = ((0, 0, 1),) + tuple((400 + i, -i, 2) for i in range(63))
    yield "adversarial alternating clearance", ("fixture", tuple(
        (0, (2 if i % 2 else -2, 0, 1), table) for i in range(48)))
    churn = []
    for i in range(80):
        n = 17 + (i % 11)
        stop = i % n if i < 25 else (n - 2 if i >= 60 else -1)
        churn.append((0, 1, tuple((int(j != stop), 0, 1) for j in range(n))))
    yield "churn then quiet then recovery", ("stock", tuple(churn))
    # Four stock positions take turns running out while all values change.
    yield "fixed width rotation", ("stock", tuple(
        (0, 1, tuple((i + t, i + t, int(i == fault)) for i in range(48)))
        for t, fault in enumerate((24, 31, 39, 42) * 16)))
    limit = 1 << 26
    yield "integer gate boundary", ("fixture", tuple(
        (0, (0, 0, r), ((x, 0.0, 0),))
        for r in (limit - 1, limit, limit + 1)
        for x in (float(r - 1), float(r), float(r + 1))))
    x = float(1 << 54)
    yield "rounded projection", ("fixture", ((0, (x, 0, 1.0), ((x, 0, 1.0),)),))
    yield "overflowed square", ("fixture", ((0, (0, 0, 1.4e154), ((3 * 10**154, 0, 0),)),))


def main(trial_path, rival_path):
    original = _load("original", trial_path)
    rival = _load("rival", rival_path)
    methods = (original.direct, original.strong, original.optimized,
               rival.competitor, improved)
    counts = {}
    mismatches = []
    known = []
    jobs = replies = 0

    def compare(label, payload, measure=False, seed=None):
        nonlocal jobs, replies
        expected = _oracle(*payload)
        jobs += 1
        replies += len(expected)
        for i, fn in enumerate(methods):
            try:
                actual = fn(payload)
                if (fn is rival.competitor and label in ("rounded projection", "overflowed square")
                        and type(actual) is tuple and len(actual) == 1 and actual[0] is True
                        and expected == (False,)):
                    print("DISAGREEMENT", label, fn.__name__, "returned", actual, "expected", expected)
                    known.append(label)
                    continue
                _verify(actual, expected)
                if measure:
                    totals = counts.setdefault(label, [0] * len(methods))
                    totals[i] += _visits(fn, payload, expected)
            except Exception as error:
                mismatches.append((label, fn.__name__))
                print("DISAGREEMENT", label, "seed", seed, fn.__name__, repr(error))

    for seed in (1, 2):
        for name, job in original.cases(seed).items():
            compare(name, job, True, seed)
    for label, job in _examples():
        compare(label, job, label in ("churn then quiet then recovery", "fixed width rotation"))
    print("constraint visits", *(fn.__name__ for fn in methods))
    for label, totals in counts.items():
        print(label, *totals)
    print(jobs, "jobs,", replies, "replies per method,",
          len(known), "known rival disagreements,", len(mismatches), "other disagreements")
    if mismatches:
        raise AssertionError(mismatches)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check.py TRIAL_FILE COMPETITOR_FILE")
    main(*sys.argv[1:])
