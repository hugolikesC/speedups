"""Run standalone, or pass --target with the reviewed experiment on PYTHONPATH."""

from dataclasses import dataclass
from itertools import product
import sys


@dataclass
class Counts:
    items: int = 0      # contributions evaluated
    runs: int = 0       # range calls or nonempty prefix extensions
    setup: int = 0      # initial cache references and tag cells
    probes: int = 0     # anchor slots or prefix directories consulted
    pairs: int = 0      # matching anchors with two endpoint offsets computed
    stores: int = 0     # cache field, clock or prefix writes after setup
    evictions: int = 0


class Scan:
    def __init__(self, contribution):
        self.point = contribution
        self.work = Counts()

    def __call__(self, row, a, b):
        self.work.items += b - a
        self.work.runs += 1
        result = 0
        for i in range(a, b):
            result += self.point(row[i])
        return result


class Span:
    """Grow two relative prefix lists from each source's first nonempty start."""

    def __init__(self, sources, scan):
        self.sources, self.point, self.work = sources, scan.point, scan.work
        self.directory = [None] * len(sources)
        self.work.setup = len(sources)

    def query(self, owner, a, b):
        if a == b:
            return 0
        row, w = self.sources[owner], self.work
        w.probes += 1
        entry = self.directory[owner]
        if entry is None:
            entry = self.directory[owner] = (a, [0], [0])
            w.stores += 6  # three tuple cells, two zeros, one directory write
        origin, left, right = entry
        lo, hi = origin + 1 - len(left), origin + len(right) - 1
        if a < lo:
            w.runs += 1
            for i in range(lo - 1, a - 1, -1):
                left.append(left[-1] - self.point(row[i]))
                w.stores += 1
                w.items += 1
        if b > hi:
            w.runs += 1
            for i in range(hi, b):
                right.append(right[-1] + self.point(row[i]))
                w.stores += 1
                w.items += 1
        pa = left[origin - a] if a < origin else right[a - origin]
        pb = left[origin - b] if b < origin else right[b - origin]
        return pb - pa


class Anchor:
    __slots__ = "owner", "age", "a", "b", "total"

    def __init__(self):
        self.owner = self.age = -1


class Nearest:
    """Keep several moving windows per owner under one global slot budget."""

    def __init__(self, sources, scan, capacity=4):
        self.sources, self.scan = sources, scan
        self.slots = [Anchor() for _ in range(capacity)]
        self.tick = 0
        scan.work.setup = 3 * capacity + 1

    def query(self, owner, a, b):
        if a == b:
            return 0
        row, w = self.sources[owner], self.scan.work
        cost, best, oldest = b - a, None, self.slots[0]
        for slot in self.slots:
            w.probes += 1
            if slot.age < oldest.age:
                oldest = slot
            if slot.owner == owner:
                w.pairs += 1
                distance = abs(slot.a - a) + abs(slot.b - b)
                if distance < cost:
                    cost, best = distance, slot
                    if not cost:
                        break
        self.tick += 1
        w.stores += 2  # clock and selected age
        if best is None:
            best = oldest
            w.evictions += best.owner != -1
            best.owner = owner
            w.stores += 1
            total = self.scan(row, a, b)
        elif not cost:
            best.age = self.tick
            return best.total
        else:
            total = best.total
            if a != best.a:
                total += self.change(row, a, best.a)
            if b != best.b:
                total += self.change(row, best.b, b)
        best.a, best.b, best.total, best.age = a, b, total, self.tick
        w.stores += 3
        return total

    def change(self, row, start, stop):
        if start < stop:
            return self.scan(row, start, stop)
        return -self.scan(row, stop, start)


def observed(target, sources, scan, capacity):
    """Instrument the reviewed code from outside, with minimum 1 and extra 0."""
    engine = target(sources, scan, capacity, 1, 0, True)
    w = scan.work
    w.setup = 3 * capacity

    def query(owner, a, b):
        slot = engine.slots[owner % capacity]
        old, before = slot.owner, w.runs
        reply = engine.query(owner, a, b)
        if a != b:
            w.probes += 1
            if old == owner:
                w.pairs += 1
                if w.runs != before:
                    w.stores += 3
            elif slot.owner == owner:
                w.stores += 5
                w.evictions += old != -1
            else:
                w.stores += 1
        return reply

    return query


def verify(sources, events, point, target, capacity=4, label=None):
    direct = Scan(point)
    expected = [direct(sources[k], a, b) for k, a, b in events]
    spans = {}
    for owner, a, b in events:
        if a < b:
            lo, hi = spans.get(owner, (a, b))
            spans[owner] = min(lo, a), max(hi, b)
    rows = [("direct", direct.work)]
    saved = []
    for method in ("span", "nearest", "reviewed"):
        meter = Scan(point)
        if method == "span":
            query = Span(sources, meter).query
        elif method == "nearest":
            query = Nearest(sources, meter, capacity).query
        elif target is not None:
            query = observed(target, sources, meter, capacity)
        else:
            continue
        answers = []
        for k, a, b in events:
            value = query(k, a, b)
            assert type(value) is int and value == expected[len(answers)]
            answers.append(value)
        saved.append(answers)
        del query
        rows.append((method, meter.work))
        if method == "span":
            span = sum(hi - lo for lo, hi in spans.values())
            assert meter.work.items == span
            assert meter.work.stores == span + 6 * len(spans)
        else:
            assert meter.work.items <= direct.work.items
    assert all(answers == expected for answers in saved)
    if label:
        for name, counts in rows:
            print(label, len(events), name, *vars(counts).values())


def cases():
    # Each query asks for the number of marked pixels in a horizontal interval
    # of 16-pixel vertical strips. All 64 keys within a row are distinct.
    for label, owners, offsets, stride, width in (
        ("pan", (0,), (0,), 2, 512),
        ("split", (0, 0), (0, 4096), 2, 512),
        ("gap", (0, 0), (0, 8000), 2, 32),
        ("alias", (0, 4), (0, 0), 2, 512),
        ("stride", (0,), (0,), 80, 512),
        ("five", (0, 1, 2, 3, 4), (0,) * 5, 2, 512),
        ("islands", (0,) * 5, (0, 1500, 3000, 4500, 6000), 2, 512),
        ("tiny", (0,), (0,), 3, 7),
    ):
        queries = []
        for i in range(64):
            turn, lane = divmod(i, len(owners))
            a = offsets[lane] + stride * turn
            queries.append((owners[lane], a, a + width))
        assert len(set(queries)) == len(queries)
        yield label, queries


def checks(target):
    # Independent signed data, including negative totals and wide integers.
    rows = ((7, -(1 << 80), 5), (0, 23, -9))
    alphabet = tuple((k, a, b) for k in range(2)
                     for a in range(4) for b in range(a, 4))
    for events in product(alphabet, repeat=3):
        verify(rows, events, int, target, 2)
    for cap in (1, 2, 4):
        rows = tuple(tuple((i * 11 + k) % 17 - 8 for i in range(64))
                     for k in range(7))
        events = []
        for r in range(80):
            k, a = (r * 5) % 7, (r * 11) % 16
            events.extend(((k, a, a + 38), (k, a, a + 38), (k, a + 2, a + 36),
                           (k, a, a + 40), (k, 0, 0), (k, 1, 64)))
        verify(rows, events, int, target, cap)


def run(target=None):
    checks(target)
    sources = tuple(tuple(((i + 3) * (i + 11 + k) + 71 * k) % 65536
                          for i in range(8192)) for k in range(5))
    print("case requests method items runs setup probes pairs stores evictions")
    for name, events in cases():
        verify(sources, events, int.bit_count, target, label=name)


if __name__ == "__main__":
    if sys.argv[1:] == ["--target"]:
        from experiment import Windows
        run(Windows)
    else:
        run()
