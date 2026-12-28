"""Ordered schedule queries. Optionally pass a directory with the frozen experiment.py."""

from collections import OrderedDict
from dataclasses import dataclass
from random import Random
import sys

PAGE = 64
WIDTH = 32


def run(data, lo, hi, t):
    release, length, due = data[lo]
    t = max(t, release) + length
    late = t - due
    for i in range(lo + 1, hi):
        release, length, due = data[i]
        t = max(t, release) + length
        late = max(late, t - due)
    return t, late


def worst(old, new):
    return new if old is None else max(old, new)


def compile_span(data, lo, hi):
    # Finish(t) = max(t + d, f). Worst lateness(t) = max(t + u, v).
    release, d, due = data[lo]
    f = release + d
    u, v = d - due, f - due
    for i in range(lo + 1, hi):
        release, length, due = data[i]
        d += length
        f = max(f, release) + length
        u = max(u, d - due)
        v = max(v, f - due)
    return d, f, u, v


def combine(left, right):
    d, f, u, v = left
    e, g, w, z = right
    return d + e, max(f + e, g), max(u, d + w), max(v, f + w, z)


@dataclass
class Work:
    raw: int = 0
    raw_calls: int = 0
    compiled: int = 0
    builds: int = 0
    combines: int = 0
    takes: int = 0
    joins: int = 0
    checks: int = 0
    trials: int = 0
    admissions: int = 0
    writes: int = 0
    drops: int = 0
    allocated: int = 0
    freed: int = 0
    child_reads: int = 0

    def values(self):
        return (4 * self.raw - self.raw_calls + 7 * self.compiled - 4 * self.builds
                + 8 * self.combines + 4 * self.takes + self.joins)


class Direct:
    def __init__(self, data):
        self.data, self.c = data, Work()

    def raw(self, lo, hi, t, late):
        self.c.raw += hi - lo
        self.c.raw_calls += 1
        self.c.joins += late is not None
        t, part = run(self.data, lo, hi, t)
        return t, worst(late, part)

    def build(self, lo, hi):
        self.c.compiled += hi - lo
        self.c.builds += 1
        return compile_span(self.data, lo, hi)

    def take(self, transfer, t, late):
        self.c.takes += 1
        self.c.joins += late is not None
        d, f, u, v = transfer
        return max(t + d, f), worst(late, max(t + u, v))

    def apply(self, request):
        t, pieces = request
        late = None
        for lo, hi in pieces:
            if lo < hi:
                t, late = self.consume(lo, hi, t, late)
        return t, late

    consume = raw


class Exact(Direct):
    """One operator per exact interval, FIFO replacement."""
    def __init__(self, data):
        super().__init__(data)
        self.cache = OrderedDict()

    def consume(self, lo, hi, t, late):
        key = lo, hi
        self.c.checks += 1
        op = self.cache.get(key)
        if op is None:
            if len(self.cache) == WIDTH:
                self.cache.popitem(last=False)
                self.c.drops += 1
            self.cache[key] = op = self.build(lo, hi)
            self.c.writes += 1
        return self.take(op, t, late)


class Tree(Direct):
    """Static range index for all full pages of this immutable source."""
    leaves_only = False

    def __init__(self, data):
        super().__init__(data)
        self.tree = []
        self.base = self.stop = 0
        if len(data) >= PAGE:
            self.install(0, len(data) // PAGE)

    def install(self, a, b):
        c = self.c
        c.admissions += 1
        c.freed += len(self.tree)
        self.base, self.stop = a, b
        self.size = n = 1 << (b - a - 1).bit_length()
        self.tree = nodes = [None] * (2 * n)
        c.allocated += len(nodes)
        for i in range(b - a):
            start = (i + a) * PAGE
            nodes[n + i] = self.build(start, start + PAGE)
            c.writes += 1
        for i in range(n - 1, 0, -1):
            l, r = nodes[2 * i], nodes[2 * i + 1]
            c.child_reads += 2
            if l is not None and r is not None:
                nodes[i] = combine(l, r)
                c.combines += 1
                c.writes += 1

    def covered(self, a, b, lo, hi, t, late):
        if lo < a * PAGE:
            t, late = self.raw(lo, a * PAGE, t, late)
        pos = self.size + a - self.base
        end = pos + b - a
        while pos < end:
            # Largest aligned subtree that fits, consumed strictly left to right.
            step = 1 if self.leaves_only else min(pos & -pos, 1 << ((end - pos).bit_length() - 1))
            t, late = self.take(self.node(pos // step), t, late)
            pos += step
        if b * PAGE < hi:
            t, late = self.raw(b * PAGE, hi, t, late)
        return t, late

    def node(self, i):
        return self.tree[i]

    def consume(self, lo, hi, t, late):
        a, b = (lo + PAGE - 1) // PAGE, hi // PAGE
        self.c.checks += 1
        if a >= b:
            return self.raw(lo, hi, t, late)
        return self.covered(a, b, lo, hi, t, late)


class Demand(Tree):
    """An integer-keyed sparse tree. Materialize only requested subtrees."""
    budget = 0

    def __init__(self, data):
        Direct.__init__(self, data)
        pages = len(data) // PAGE
        self.size = 1 << (max(1, pages) - 1).bit_length()
        self.base = 0
        self.tree = OrderedDict() if self.budget else {}

    def node(self, i):
        op = self.tree.get(i)
        if op is None:
            if i >= self.size:
                start = (i - self.size) * PAGE
                op = self.build(start, start + PAGE)
            else:
                self.c.child_reads += 2
                op = combine(self.node(i * 2), self.node(i * 2 + 1))
                self.c.combines += 1
            if self.budget and len(self.tree) >= self.budget:
                self.tree.popitem(last=False)
                self.c.drops += 1
            self.tree[i] = op
            self.c.writes += 1
        return op


class Capped(Demand):
    """Same number of records as the frozen cache, with larger payloads."""
    budget = WIDTH


class Pages(Capped):
    """Spend the entire record budget on leaves instead of inner nodes."""
    leaves_only = True


class Window(Tree):
    """One trial interval and a bounded tree of reusable transfer operators."""
    def __init__(self, data):
        Direct.__init__(self, data)
        self.tree, self.trial = [], ()
        self.base = self.stop = 0
        self.recent = False

    def consume(self, lo, hi, t, late):
        x, y = (lo + PAGE - 1) // PAGE, hi // PAGE
        self.c.checks += 1
        if x >= y:
            return self.raw(lo, hi, t, late)
        a, b = max(x, self.base), min(y, self.stop)
        if a < b:
            self.recent = True
        else:
            overlap = self.trial and self.trial[0] < y and x < self.trial[1]
            if not overlap or self.recent:
                if overlap:
                    self.recent = False
                self.trial = x, y
                self.c.trials += 1
                return self.raw(lo, hi, t, late)
            a = max(x, self.trial[0])
            b = min(y, self.trial[1], a + WIDTH)
            self.trial = ()
            self.install(a, b)
        return self.covered(a, b, lo, hi, t, late)


def data_for(seed):
    r = Random(seed).random
    return tuple((int(3000 * r()), 1 + int(19 * r()), int(9000 * r()))
                 for _ in range(16384))


def streams(seed):
    r = Random(seed + 10).random
    edits, slide, pairs, repeat, cliff = [], [], [], [], []
    for i in range(32):
        t = 3100 + i * 79
        lo, hi = 4096 + int(85 * r()), 6144 - int(85 * r())
        cut = lo + 200 + int(1400 * r())
        left, right = (lo, cut), (cut, hi)
        extra = (cut - 35, cut + 36)
        choices = ((left, right), (right, left), (left, extra, extra, right),
                   ((lo, cut - 35), (cut + 36, hi)))
        edits.append((t, ((lo, hi),) if i < 2 else choices[i % 4]))
        j = (512 * i) % (16384 - 2048 + 512)
        slide.append((t, ((j, j + 2048),)))
        j = (i // 2 % 8) * 2048
        pairs.append((t, ((j, j + 2048),)))
        repeat.append((120, ((4077, 6130),)))
        cliff.append((t, ((0, PAGE * (WIDTH + 1)),)))
    return {"recut": edits, "slide": slide, "pairs": pairs, "repeat": repeat, "cliff": cliff}


def oracle(data, request):
    t, pieces = request
    late = None
    for lo, hi in pieces:
        for i in range(lo, hi):
            r, p, due = data[i]
            if t < r:
                t = r
            t += p
            if late is None or late < t - due:
                late = t - due
    return t, late


def show(name, c):
    print(name, c.raw + c.compiled, c.values(), c.raw, c.raw_calls, c.compiled,
          c.builds, c.combines, c.takes, c.joins, c.checks, c.trials,
          c.admissions, c.writes, c.drops, c.allocated, c.freed, c.child_reads)


def compare(data, requests, original, report=True):
    expected = [oracle(data, req) for req in requests]
    for method in (Direct, Exact, Tree, Demand, Capped, Pages, Window):
        obj = method(data)
        saved = [obj.apply(req) for req in requests]
        c = obj.c
        del obj
        assert saved == expected, method.__name__
        if report:
            show(method.__name__, c)
    if original is None:
        return
    obj = original(run, None, worst, lanes=1, width=WIDTH, page=PAGE)
    src = obj.source(data)
    adapted = [(t, tuple((src, a, b) for a, b in spans)) for t, spans in requests]
    saved = [obj.apply(req) for req in adapted]
    old = obj.c
    del obj
    assert saved == expected
    if report:
        nonempty = sum(late is not None for _, late in expected)
        c = Work(raw=old.visits, raw_calls=old.calls,
                 joins=old.calls + old.hits - nonempty, checks=old.probes,
                 trials=old.trials + old.reprieves, admissions=old.admits,
                 writes=old.probes - old.hits, drops=old.conflicts,
                 allocated=old.allocated, freed=old.released)
        show("Frozen", c)
        print("eligible/hits/pause/reprieve", old.eligible, old.hits, old.paused, old.reprieves)


def main():
    original = None
    if len(sys.argv) > 1:
        sys.path.insert(0, sys.argv[1])
        from experiment import Memo
        original = Memo
    print("method visits ops raw calls compiled builds merges takes joins checks trials",
          "admits writes drops cells freed children")
    for seed in (37, 83):
        data = data_for(seed)
        for name, reqs in streams(seed).items():
            print(seed, name, len(reqs), sum(len(spans) for _, spans in reqs))
            compare(data, reqs, original)
        # Vary release-time binding, touch page edges, duplicate and reverse pieces.
        extra = [(77, ()), (0, ((0, 0),))]
        for i in range(65):
            a, b = (i, i + 192), (255 - i, 320 + i)
            extra.extend(((0, (a, b, a)), (i * 53, (b, a)), (42, (b, b))))
        compare(data, extra, original, False)
    print("All complete and saved replies agree.")


if __name__ == "__main__":
    main()
