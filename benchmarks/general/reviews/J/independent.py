"""Exact range reuse, independent controls and a disjoint-run alternative.

Run with Python 3.10+ and no arguments. Optionally supply a reviewed directory
containing experiment.py to check its WindowMap on the same inputs.
"""

from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from itertools import chain, islice, product
from random import Random
import json
import sys
import zlib


class RunMap:
    """Serial calls only. Use one fixed, total worker with shareable results.

    Keep disjoint sorted intervals. Adopt the middle of a new reply, retaining
    any old runs that cross a boundary. On overflow clip the far ends first.
    """

    def __init__(self, at, capacity, guard=True):
        if type(capacity) is not int or capacity < 0:
            raise ValueError("expected a nonnegative integer capacity")
        self.at, self.capacity, self.guard = at, capacity, guard
        self.clear()

    def clear(self):
        self.pages = []
        self.live = self.probes = self.victims = self.moves = 0
        self.pending, self.deferred, self.rechecks = None, 0, 0

    def _end(self, page):
        self.probes += 1
        return page[1]

    def __call__(self, lo, hi):
        if hi <= lo:
            return ()
        pages, cap = self.pages, self.capacity
        i = j = bisect_right(pages, lo, key=self._end)
        a, b = lo, hi  # The middle to install, excluding straddling old runs.
        cursor, missing, parts = lo, 0, []
        for k in range(i, len(pages)):
            x, y, values = pages[k]
            self.probes += 1
            if x >= hi:
                break
            if x <= lo and hi <= y:
                return values if (x, y) == (lo, hi) else values[lo-x:hi-x]
            if x < lo:
                a, i = y, i + 1
            if y > hi:
                b = x
            else:
                j = k + 1
            if cursor < x:
                parts.append(map(self.at, range(cursor, x)))
                missing += x - cursor
                cursor = x
            stop = min(hi, y)
            parts.append(values if cursor == x and stop == y else
                         map(values.__getitem__, range(cursor-x, stop-x)))
            cursor = stop
        if cursor < hi:
            parts.append(map(self.at, range(cursor, hi)))
            missing += hi - cursor
        out = tuple(parts[0]) if len(parts) == 1 else tuple(chain.from_iterable(parts))
        if len(out) != hi - lo:
            raise ValueError("worker raised StopIteration")
        if not missing or not cap:
            return out
        if len(out) > cap:
            if self.live < cap:
                self.pages = [(lo, lo + cap, out[:cap])]
                self.live = cap
            return out
        # A cold, disjoint fill into a full cache may force a larger copy
        # than the entire reply. Require a revisit to justify such a trim.
        if self.guard and self.live == cap and missing == len(out) and 2*missing < cap:
            self.victims += 2
            edge = pages[0] if lo - pages[0][0] >= pages[-1][1] - hi else pages[-1]
            if len(edge[2]) > 2*missing:
                self.rechecks += self.pending is not None
                if not self.pending or self.pending[1] <= lo or hi <= self.pending[0]:
                    self.pending = lo, hi
                    self.deferred += 1
                    return out
        self.pending = None
        values = out if (lo, hi) == (a, b) else out[a-lo:b-lo]
        if j - i != 1:
            self.moves += len(pages) - j
        pages[i:j] = [(a, b, values)]
        self.live += missing
        if self.live > cap:
            self._clip(lo, hi)
        return out

    def _clip(self, lo, hi):
        # Remove only cells outside the current reply. Delay bulk deletions
        # so a long sequence of victims shifts the surviving list just once.
        pages = self.pages
        i, j = 0, len(pages)
        while self.live > self.capacity:
            excess = self.live - self.capacity
            self.victims += 2
            if lo - pages[i][0] >= pages[j-1][1] - hi:
                a, b, values = pages[i]
                n = min(excess, min(lo, b) - a)
                if a + n == b:
                    i += 1
                else:
                    pages[i] = a + n, b, values[n:]
            else:
                a, b, values = pages[j-1]
                n = min(excess, b - max(hi, a))
                if b - n == a:
                    j -= 1
                else:
                    pages[j-1] = a, b - n, values[:-n]
            self.live -= n
        del pages[j:]
        if i:
            self.moves += j - i
            del pages[:i]


class Tagged:
    """Competing control. One dense array with full integer tags."""

    def __init__(self, at, capacity):
        self.at, self.slots = at, [None] * capacity

    def get(self, index):
        key = index % len(self.slots)
        old = self.slots[key]
        if old is not None and old[0] == index:
            return old[1]
        value = self.at(index)
        self.slots[key] = index, value
        return value

    def __call__(self, lo, hi):
        return tuple(map(self.get if self.slots else self.at, range(lo, hi)))


def examples():
    # Already indexed inputs. Materialize them once, outside all caches.
    tiles = tuple(zlib.compress(bytes((5*x + 3*y + i) % 256
                                     for y in range(32) for x in range(32)))
                  for i in range(192))
    events = tuple(json.dumps([i, "café", 17*i % 19], ensure_ascii=False).encode()
                   for i in range(192))
    fares = ((390, 38, 13), (415, 32, 29), (455, 27, 17), (503, 23, 11),
             (575, 19, 7), (644, 16, 20), (766, 12, 16), (929, 8, 19))

    def price(i):
        kg, zone = 1 + 11*i % 53, 7*i % 5
        return min((base + rate*kg + fee*zone, k)
                   for k, (base, rate, fee) in enumerate(fares))

    def event(i):
        return tuple(json.loads(events[i]))

    def tile(i):
        return zlib.decompress(tiles[i])

    print("Source setup", len(tiles), "tiles", sum(map(len, tiles)), "compressed bytes,",
          len(events), "event rows", sum(map(len, events)), "bytes,", len(fares), "rates")
    pan = ((0, 48), (16, 64), (32, 80), (16, 64))
    yield "pan", tile, pan * 4
    yield "join", tile, ((16, 48), (56, 88), (0, 104), (32, 72))
    yield "labels", event, ((16, 40), (112, 136)) * 3
    yield "limit", price, ((0, 96), (96, 97), (1, 96))
    yield "near", price, ((64, 160), (0, 48), (64, 112), (0, 48))
    yield "far", price, ((64, 160), (0, 48), (112, 160), (0, 48))
    yield "preview", price, ((8, 43), (32, 61), (46, 76), (9, 48), (18, 52))
    yield "return", tile, ((72, 120),) + ((0, 48), (144, 192)) * 3
    yield "repeat", tile, ((0, 64),) + ((32, 96),) * 4
    yield "edits", price, ((0, 96),) + tuple((i, i+1) for i in range(96, 104))
    yield "tiny", price, ((0, 96),) + ((96, 97),) * 3
    yield "scan", event, tuple((i, i+32) for i in range(0, 192, 32))
    yield "sparse", event, tuple((i, i+1) for i in reversed(range(96))) + ((0, 96),)


def observe(window):
    """Observe only search, pairing and extra prefix iteration in the target."""
    class Observed(window):
        probes = victims = skip = moves = 0

        def _pair(self, *args):
            self.victims += 1
            return super()._pair(*args)

        def _part(self, values, start, stop):
            part = super()._part(values, start, stop)
            if isinstance(part, islice):
                self.skip += start
            return part

        @property
        def pages(self):
            return self._pages

        def __call__(self, lo, hi):
            if self.pages and lo < hi:
                a, b, _ = self.pages[0]
                self.probes += 1 if a <= lo and hi <= b else len(self.pages)
            return super().__call__(lo, hi)

    return Observed


def measure(method, worker, requests, answers, window, cap=96):
    """Outside the cache. Count logical records separately from value slots."""
    work, c, retained = [], Counter(), []

    def at(index):
        work.append(index)
        return worker(index)

    if not cap and method in ("tag", "lru", "pin"):
        method = "direct"
    ranged = method in ("window", "runs", "raw")
    if method == "window":
        read = observe(window)(at, cap)
    elif ranged:
        read = RunMap(at, cap, guard=method == "runs")
    elif method == "tag":
        read = Tagged(at, cap)
        c["setup"] = cap
    elif method == "pin":
        # Cold fill with no replacement, a useful control for the prefix proof.
        store, absent = {}, object()

        def pinned(index):
            value = store.get(index, absent)
            if value is absent:
                value = at(index)
                if len(store) < cap:
                    store[index] = value
            return value

        def read(lo, hi):
            return tuple(map(pinned, range(lo, hi)))
    else:
        get = lru_cache(maxsize=cap)(at) if method == "lru" else at
        def read(lo, hi):
            return tuple(map(get, range(lo, hi)))

    for (lo, hi), want in zip(requests, answers, strict=True):
        before = tuple(read.pages) if ranged else ()
        offset = len(work)
        out = read(lo, hi)
        assert type(out) is tuple and out == want
        retained.append(out)
        assert work[offset:] == sorted(set(work[offset:]))
        if ranged:
            assert work[offset:] == [i for i in range(lo, hi)
                                     if not any(a <= i < b for a, b, _ in before)]
        if not any(out is p[2] for p in before):
            c["cells"] += len(out)
        if ranged:
            after = read.pages
            for page in before:
                if not any(page is p for p in after):
                    c["drop"] += 1
                    c["retire"] += len(page[2])
            for page in after:
                if not any(page is p for p in before):
                    c["add"] += 1
                    if page[2] is not out:
                        c["copy"] += len(page[2])
            c["peak"] = max(c["peak"], sum(len(p[2]) for p in after))
            c["parts"] = max(c["parts"], len(after))
    if ranged:
        c.update(probe=read.probes, keep=read.victims, move=read.moves,
                 skip=getattr(read, "skip", 0), defer=getattr(read, "deferred", 0),
                 prev=getattr(read, "rechecks", 0))
        read.clear()
    elif method == "pin":
        c["probe"], c["peak"], c["add"] = c["cells"], len(store), len(store)
    elif method in ("tag", "lru"):
        c["probe"] = c["cells"]
        c["peak"] = (sum(x is not None for x in read.slots)
                     if method == "tag" else get.cache_info().currsize)
        c["add"] = len(work)
        c["drop"] = c["retire"] = c["add"] - c["peak"]
        if method == "lru":
            c["touch"] = c["probe"] - len(work)
    c["calls"] = len(work)
    assert c["peak"] <= cap and tuple(retained) == answers
    return c


def tables(window):
    base = ["direct", "tag", "lru", "pin", "runs"] + (["window"] if window else [])
    keys = "calls cells setup probe keep add drop retire copy move skip touch defer prev peak parts".split()
    for case, worker, requests in examples():
        answers = tuple(tuple(worker(i) for i in range(a, b)) for a, b in requests)
        distinct = {i for a, b in requests for i in range(a, b)}
        print(f"\n{case}  {len(requests)} requests  {len(distinct)} distinct")
        print("method", "".join(f"{k:>7}" for k in keys))
        counts = {}
        names = base + (["raw"] if case in ("edits", "tiny") else [])
        for name in names:
            c = measure(name, worker, requests, answers, window)
            print(f"{name:6}", "".join(f"{c[k]:7}" for k in keys))
            counts[name] = c["calls"]
        if case in ("pan", "limit", "return", "near", "far"):
            expected = {"pan": (768, 80, 80, 80, 80, 176),
                        "limit": (192, 97, 97, 97, 97, 192),
                        "return": (336, 144, 144, 240, 336, 144),
                        "near": (240, 176, 192, 192, 144, 192),
                        "far": (240, 208, 144, 192, 240, 192)}[case]
            assert tuple(counts.values()) == expected[:len(names)], counts


def audit(cls, cap, trace):
    """Verify exact gaps against snapshots, persisted replies and prefix bounds."""
    seen, held, calls = set(), [], []
    run = cls(lambda i: calls.append(i) or (i, -i), cap)
    covered = set()
    for step, (a, b) in enumerate(trace):
        positions = range(a, b)
        old = len(calls)
        previous = getattr(run, "deferred", 0)
        reply = run(a, b)
        want = tuple((i, -i) for i in positions)
        assert type(reply) is tuple and reply == want
        held.append((reply, want))
        assert calls[old:] == [i for i in positions if i not in covered]
        if cls is RunMap or step < 3:
            if len(seen) <= cap:
                assert len(calls) == len(seen.union(positions))
        seen.update(positions)
        pages = run.pages if cls is RunMap else run._pages
        occupied = sum(y-x for x, y, _ in pages)
        covered = set()
        for x, y, v in pages:
            assert x < y and v == tuple((i, -i) for i in range(x, y))
            covered.update(range(x, y))
        assert occupied <= cap and covered <= seen
        if cls is RunMap:
            assert occupied == run.live == len(covered) == min(cap, len(seen))
            assert all(p[1] <= q[0] for p, q in zip(pages, pages[1:]))
            if len(positions) <= cap and run.deferred == previous:
                assert set(positions) <= covered
        elif step < 2 and len(seen) <= cap:
            assert covered == seen
    run.clear()
    assert all(x == y for x, y in held)
    return len(calls)


def reset_and_failure(cls):
    """Values are opaque. Worker errors must leave earlier positions intact."""
    class Payload(tuple):
        __slots__ = ()
        __hash__ = None

        def __eq__(self, other):
            raise AssertionError("examined a payload")

    fail = False
    version = 0

    def at(i):
        if fail and i == 7:
            raise RuntimeError("interrupted")
        return Payload((version, i)) if i % 3 else None

    read = cls(at, 10)
    saved = (read(1, 4), read(5, 7), read(0, 7))
    pages = tuple(read.pages if cls is RunMap else read._pages)
    fail = True
    try:
        read(-1, 9)
    except RuntimeError:
        pass
    else:
        raise AssertionError("lost the worker error")
    kept = read.pages if cls is RunMap else read._pages
    assert all(p is q for p, q in zip(pages, kept, strict=True))
    fail, version = False, 1
    read.clear()
    assert read(1, 4)[0][0] == 1
    for row, start in zip(saved, (1, 5, 0), strict=True):
        for i, value in enumerate(row, start):
            assert tuple(value) == (0, i) if i % 3 else value is None


def check(window):
    if not __debug__:
        raise RuntimeError("Run without -O for verification.")
    choices = [(a, b) for a in range(-1, 2) for b in range(a+1, 3)]
    choices.extend([(0, 0), (2, -1)])
    for cls in ([RunMap, window] if window else [RunMap]):
        total = eligible = extra = 0
        for cap in range(4):
            for trace in product(choices, repeat=4):
                calls = audit(cls, cap, trace)
                total += 1
                prior = {i for a, b in trace[:3] for i in range(a, b)}
                if len(prior) <= cap:
                    eligible += 1
                    extra += calls > len(prior.union(range(*trace[-1])))
        print(cls.__name__, extra, "fourth-request losses among", eligible,
              "traces whose first three requests fit by union")
        reset_and_failure(cls)
        for m in (1, 3, 16, 31):
            for r in (1, 2, 4, 9):
                pan = ((0, 3*m), (m, 4*m), (2*m, 5*m), (m, 4*m)) * r
                assert audit(cls, 6*m, pan) == (5 if cls is RunMap else 2*r+3)*m
                back = ((3*m, 5*m),) + ((0, 2*m), (6*m, 8*m)) * r
                assert audit(cls, 4*m, back) == ((4*r+2) if cls is RunMap else 6)*m
        z = 10**70
        audit(cls, 5, ((z, z+3), (-z, -z+4), (z+2, z+5), (-z-3, -z+2)))
        rng = Random(976)
        for cap in (0, 1, 3, 7, 15, 33):
            for _ in range(12):
                batch = []
                for _ in range(40):
                    start = rng.randrange(-40, 41)
                    batch.append((start, start + rng.randrange(-2, 42)))
                audit(cls, cap, batch)
        print(cls.__name__, total, "four-request traces, scaled families and 2880 draws passed")


if __name__ == "__main__":
    target = None
    if len(sys.argv) == 2:
        from importlib.util import module_from_spec, spec_from_file_location
        from pathlib import Path

        spec = spec_from_file_location("reviewed", Path(sys.argv[1]) / "experiment.py")
        source = module_from_spec(spec)
        spec.loader.exec_module(source)
        target = source.WindowMap
    elif len(sys.argv) != 1:
        raise SystemExit("usage: independent.py [reviewed-directory]")
    check(target)
    tables(target)
