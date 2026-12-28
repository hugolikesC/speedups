"""Run with python3 -B check.py path/to/trial.py on a trusted submission."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Stream:
    """Known length, no indexing, no second pass."""

    def __init__(self, points):
        self.points = points
        self.opened = False
        self.used = 0

    def __len__(self):
        return len(self.points)

    def __iter__(self):
        assert not self.opened
        self.opened = True
        for x in self.points:
            self.used += 1
            yield x


def match(value, expected, count, groups):
    assert type(value) is tuple and len(value) == count
    for row in value:
        assert type(row) is tuple and len(row) == groups
        assert all(type(v) is int for v in row)
    assert value == expected


def describe(job, impl):
    """Compute natural work counts independently of the index builder."""
    kind, groups, rows, points = job
    budget = min(8192, len(rows) * len(points) // 2)
    if kind == "restock":
        width = max(r[2] for r in rows) - min(r[1] for r in rows)
        changes = sum(len(range(s, t, p)) for _, s, t, p, _ in rows)
        assert impl._cartons(groups, rows, points, budget) is not None
        return (f"{changes} scatters, {width} prefix adds, {len(points)} word decodes, "
                f"{groups*len(set(points))} reference group searches")
    if kind == "load":
        cuts = [x for _, a, b, _ in rows for x in (a, b)]
    elif kind == "kits":
        cuts = [-(-n // u) for _, u, _, a, _, b, _ in rows for n in (a, b)]
    else:
        cuts = [i - (-a // k) for _, a, i, c, _, _ in rows for k in range(1, c)]
    distinct = len(set(cuts))
    assert impl._reports(kind, groups, rows, points, budget) is not None
    slots = (distinct + 1) * groups
    return f"{len(cuts)} edits, {distinct} keys, {slots} slots, {len(points)} searches"


def edges():
    big = 10**80
    full = (1 << 32) - 1
    xs = (0, -1, 1, 3, 2, 4, 5, 7, -5, 8, 10, 11, big, -big, 0, 1)
    yield "load", 0, (), xs
    yield "load", 3, ((0, 0, 0, 5), (1, -1, 1, big), (1, 1, 5, -big)), xs
    yield "load", 257, tuple((0, 2*i, 2*i+1, 7) for i in range(128)), xs[:4]
    yield "load", 1, ((0, 1, 2, 7),) * 4097, xs[:4]
    yield "kits", 3, ((1, 9, 10, 3, 7, 6, 5), (0, 4, big, -5, 7, -3, 0)), xs
    yield "cards", 3, ((2, 1, 0, big, 8, -9), (0, 5, -1, big, 12, 0)), xs
    yield "cards", 1, ((0, big, 3, big, 4, 1),), xs
    yield "cards", 2, ((1, 81, 3, 1, -4, 1),), xs
    yield "cards", 3, ((0, 17, -4, 800, 5, 3),), tuple(range(-10, 24))
    for groups in (2, 32, 33):
        yield "restock", groups, ((0, 0, 1, 5, full), (groups-1, 0, 7, 3, 17)), xs
    yield "restock", 2, ((0, 0, 1, 1, full), (0, 0, 1, 1, 1)), xs
    yield "restock", 2, ((1, 0, 1, 1, -1), (0, 0, 1, 1, 9)), xs
    yield "restock", 1, ((0, -big, big, 1, 23),), xs
    yield "restock", 1, ((0, 1, 1, 1, 20),), xs
    yield "restock", 1, ((0, big, big+8, 3, 13),), tuple(big+i for i in xs)
    scaled = ((0, -13, 8*big-18, 3*big, 7), (1, 2*big-13, 7*big-8, 2*big, 19))
    yield "restock", 2, scaled, tuple(i*big-13+d for i in range(-1, 10) for d in (-1, 0, 1))
    yield "restock", 2, ((0, 0, 7, 1, 9), (1, 0, 7, 1, 3)), xs[:8]


def boundaries():
    # Every quotient change is reachable, including when the line cap is huge.
    for a in range(1, 41):
        for cap in (16, 17, 10**20):
            yield "cards", 1, ((0, a, 2, cap, 3, 4),), tuple(range(-2, 50))
    # Inspect both sides of each coarse cell. The last cell can be partial.
    for step in (1, 10**30 + 1):
        for pack in range(1, 6):
            for limit in range(1, 9):
                rows = ((0, -7, limit * step - 8, pack * step, 29),
                        (1, step - 7, 8 * step - 7, step, 13))
                xs = tuple(k * step - 7 + d for k in range(-1, 10) for d in (-1, 0, 1))
                yield "restock", 2, rows, xs


def synthetic(seed):
    rng = Random(seed)
    pick = rng.randrange
    for q in (0, 1, 3, 4, 10, 29, 64):
        for _ in range(8):
            groups = pick(1, 9)
            loads, cards, kits, stock = [], [], [], []
            for _ in range(pick(1, 16)):
                g, a = pick(groups), pick(-6, 10)
                b = a + pick(11)
                loads.append((g, a, b, pick(-10, 15)))
                cards.append((g, pick(1, 80), a, pick(1, 35), pick(-1, 5), pick(20)))
                kits.append((g, pick(1, 9), pick(10), a, pick(10), b+1, pick(10)))
                stock.append((g, a, b, pick(1, 8), pick(1000)))
            xs = tuple(pick(-10, 30) for _ in range(q))
            for kind, rows in zip(("load", "cards", "kits", "restock"),
                                  (loads, cards, kits, stock)):
                yield kind, groups, tuple(rows), xs


def main(path):
    target = load("reference_trial", path)
    impl = load("challenger", Path(__file__).with_name("competitor.py"))
    retained = []
    count = 0

    def verify(job, official=False):
        nonlocal count
        op, groups, rows, xs = job
        expected = target.direct(job)
        answer = impl.competitor(job)
        match(answer, expected, len(xs), groups)
        stream = Stream(xs)
        match(impl.competitor((op, groups, rows, stream)), expected, len(xs), groups)
        assert stream.used == len(xs)
        for other in (target.strong, target.optimized):
            match(other(job), expected, len(xs), groups)
        if official:
            retained.append((answer, expected, len(xs), groups))
        count += 1

    for seed in (1, 2):
        jobs = target.cases(seed)
        assert len(jobs) == 4
        for job in jobs.values():
            verify(job, True)
            print(seed, job[0], describe(job, impl))
            verify((*job[:3], job[3][::-1]))
            for n in (0, 1, 3, 4, 11):
                verify((*job[:3], job[3][:n]))
        for job in synthetic(seed):
            verify(job)
    for job in edges():
        verify(job)
    for job in boundaries():
        verify(job)
        op, groups, rows, xs = job
        build = impl._reports if op == "cards" else impl._cartons
        args = job if op == "cards" else job[1:]
        assert build(*args, len(rows) * len(xs) // 2) is not None
    for saved in retained:
        match(*saved)
    print(f"OK, {count} jobs checked as tuples and single-pass streams")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/trial.py")
    main(sys.argv[1])
