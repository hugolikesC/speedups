"""Bounded batch discovery, an exact-demand competitor and differential checks."""

from collections import Counter
from dataclasses import dataclass
from functools import cache
from itertools import product, repeat
import sys


@dataclass
class Work:
    scans: int = 0
    builds: int = 0
    guards: int = 0
    sets: int = 0
    sampled: int = 0
    unique: int = 0
    probes: int = 0
    pending: int = 0
    reads: int = 0
    callbacks: int = 0
    writes: int = 0


def histogram(out, data):
    out.update(zip(range(256), repeat(0)))
    out.update(Counter(data))


class Exact:
    """Independent baseline. Resolve the current batch's entire missing set."""

    def __init__(self, data, limit, work):
        self.data, self.limit, self.work = data, limit, work
        self.table = {}

    def apply(self, keys):
        table, w = self.table, self.work
        if self.data is not None and keys:
            w.guards += 1
            distinct = set(keys)
            new = [k for k in distinct if k not in table]
            w.sets += 1
            w.sampled += len(keys)
            w.unique += len(distinct)
            w.probes += len(distinct)
            w.pending += len(new)
            if len(table) + len(new) > self.limit:
                histogram(table, self.data)
                self.data = None
            else:
                for k in new:
                    table[k] = self.data.count(k)
        return tuple(map(table.__getitem__, keys))


class Quota(dict):
    """one(k) computes one answer. fill(out) supplies all 256 answers."""

    def __init__(self, limit, one, fill, work):
        self.limit, self.one, self.fill, self.work = limit, one, fill, work
        self.budget = 2 * (limit + 1) if limit < 256 else 0

    def promote(self):
        self.fill(self)
        self.one = self.fill = None
        self.budget = 0

    def __missing__(self, key):
        self.work.callbacks += 1
        if len(self) == self.limit:
            self.promote()
            return self[key]
        value = self[key] = self.one(key)
        return value

    def apply(self, keys):
        if self.budget and keys:
            w = self.work
            w.guards += 1
            left = self.limit - len(self)
            if left == 0:
                self.budget = 0
                if self.limit == 0:
                    self.promote()
            elif len(keys) > left and self.budget > left:
                sample = keys[:self.budget]
                self.budget -= len(sample)
                distinct = set(sample)
                w.sets += 1
                w.sampled += len(sample)
                w.unique += len(distinct)
                enough = len(distinct) > self.limit
                if not enough and len(distinct) > left:
                    w.probes += len(distinct)
                    enough = sum(k not in self for k in distinct) > left
                if enough:
                    self.promote()
        return tuple(map(self.__getitem__, keys))


# Separate observer run. The first pass uses only ordinary bytes.
class Observed(bytes):
    def count(self, key):
        self.work.scans += 1
        return super().count(key)

    def __iter__(self):
        self.work.builds += 1
        return super().__iter__()


class Batch(bytes):
    def __getitem__(self, index):
        part = super().__getitem__(index)
        if isinstance(index, slice):
            self.work.sets += 1
            self.work.sampled += len(part)
            self.work.unique += len(set(part))
        return part


def engine(mode, data, prices, w, target):
    premium, extra, fixed, rate = prices
    gap = len(data) - premium
    assert gap > 0
    limit = (fixed + rate * len(data)) // gap
    if mode == "memo":
        lookup = cache(data.count)
        return lambda keys: tuple(map(lookup, keys))
    if mode == "eager":
        table = {}
        histogram(table, data)
        return lambda keys: tuple(map(table.__getitem__, keys))
    if mode == "exact":
        return Exact(data, limit, w).apply
    if mode == "quota":
        return Quota(limit, data.count, lambda out: histogram(out, data), w).apply
    return target(data, prices).apply


def check_case(data, batches, prices, target, verbose=False):
    want = [tuple(data.count(k) for k in keys) for keys in batches]
    q = sum(map(len, batches))
    u = len(set(b"".join(batches)))
    premium, extra, fixed, rate = prices
    n = len(data)
    limit = (fixed + rate * n) // (n - premium)
    lazy = n + extra <= 2 * (n - premium)
    modes = ["memo", "eager", "exact", "quota"] if verbose else ["exact", "quota"]
    if target is not None:
        modes.append("target")
    runs = {m: engine(m, data, prices, Work(), target) for m in modes}
    saved = [(m, i, run(keys)) for i, keys in enumerate(batches)
             for m, run in runs.items()]
    del runs
    for m, i, answer in saved:
        assert type(answer) is tuple and answer == want[i], (m, i)
        assert all(type(x) is int for x in answer)

    costs = {}
    if verbose:
        print(" n, batches, Q, U, support, K =", n, len(batches), q, u,
              len(set(data)), limit)
    for m in modes:
        w = costs[m] = Work()
        observed = Observed(data)
        observed.work = w
        run = engine(m, observed, prices, w, target)
        for keys, expected in zip(batches, want):
            if m == "target":
                keys = Batch(keys)
                keys.work = w
            assert run(keys) == expected
        # Derive table traffic from actual scan, build and prefix events.
        w.reads = q
        if m == "target":
            w.guards = int(q > 0) if lazy else 0
            if lazy:
                w.callbacks = w.scans + int(w.builds and w.unique <= limit)
            else:
                w.reads -= w.scans
                charged = 0
                for batch in batches:
                    w.guards += bool(batch)
                    charged += len(batch)
                    if charged > limit:
                        break
        w.reads += max(0, w.callbacks - w.scans)
        inserts = 0 if m == "target" and not lazy else w.scans
        w.writes = inserts + w.builds * (256 + len(set(data)))
        if m == "memo":
            assert w.scans == u and not w.builds
        elif m == "eager":
            assert w.builds == 1 and not w.scans
        elif m != "target" or lazy:
            assert w.builds == int(u > limit)
            assert w.scans <= min(u, limit)
        else:
            assert w.builds == int(q > limit)
        if verbose:
            print(m, *vars(w).values())
    a, b = costs["exact"], costs["quota"]
    assert a.scans <= b.scans
    assert b.sampled <= (2 * (limit + 1) if limit < 256 else 0)
    if target and lazy:
        assert b.scans <= costs["target"].scans
    return costs


def scenarios():
    # Each row is an exact mask of the eight options selected on an order.
    data = bytes(j % 64 if j % 5 else 0 for j in range(4096))
    prices = (32, 256, 2048, 32)
    start = bytes(range(8))
    more = bytes(range(8, 33))
    refresh = start * 4
    tail = [b"", bytes([255, 0, 63, 0, 12, 255])]
    yield "details", data, [b"", start, more] + tail, prices
    yield "expanded", data, [start, more, bytes(range(256))] + tail, prices
    yield "refresh", data, [start, refresh, refresh, more] + tail, prices
    yield "hidden", data, [start, bytes(66) + more] + tail, prices
    yield "opening", data, [bytes(range(65))] + tail, prices
    yield "small-view", data, [start] + [refresh] * 12, prices
    yield "cohort", data[:192], [bytes(range(4))] * 13, prices


def main():
    target = None
    if "--target" in sys.argv[1:]:
        from experiment import Online
        target = Online
    print("mode", *Work.__annotations__)
    for name, *case in scenarios():
        print(name)
        check_case(*case, target, True)
    checked = 0
    for seq in product((0, 2, 255), repeat=4):
        for cut in range(5):
            keys = bytes(seq)
            for k in range(4):
                check_case(b"\0\2\2\2", [b"", keys[:cut], b"", keys[cut:]],
                           (0, 0, 0, k), target)
                checked += 1
    for k in (0, 1, 31, 32, 254, 255, 256, 257):
        for batches in ([], [b""], [b"\xff", bytes(range(256)), b"\xff\0"]):
            check_case(b"\1\1\2", batches, (0, 0, 0, k), target)
            checked += 1
    for t in (1, 2, 4, 8, 16, 32, 64, 128):
        data = bytes(range(64)) * 3
        costs = check_case(data, [bytes(range(4))] * (t + 1),
                           (32, 256, 4 * t * 160, 0), target)
        assert costs["exact"].scans == costs["quota"].scans == 4
        if target:
            assert (costs["target"].scans, costs["target"].builds) == (4 * t, 1)
        checked += 1
    print(checked, "additional streams passed")


if __name__ == "__main__":
    main()
