"""Bounded reuse of pure intermediate values in ordered output batches."""

from collections import OrderedDict
from dataclasses import dataclass


@dataclass
class Counts:
    # Optional accounting for one run. No historical trace is stored.
    maps: int = 0
    links: int = 0
    windows: int = 0
    peak_heads: int = 0
    peak_victims: int = 0


def direct(rows, derive, emit):
    return [emit(derive(key), arg) for key, arg in rows]


class LRU:
    def __init__(self, capacity):
        assert capacity > 0
        self.capacity = capacity
        self.cache = OrderedDict()

    def apply(self, rows, derive, emit, counts=None):
        c = Counts() if counts is None else counts
        cache, absent = self.cache, object()
        out = [None] * len(rows)
        for i, (key, arg) in enumerate(rows):
            value = cache.get(key, absent)
            c.maps += 1
            if value is absent:
                if len(cache) == self.capacity:
                    cache.popitem(last=False)
                    c.maps += 1
                value = derive(key)
                cache[key] = value
            else:
                cache.move_to_end(key)
            c.maps += 1
            out[i] = emit(value, arg)
        return out


class Deferred:
    """Keep LRU order while holding evicted values until a window closes."""

    def __init__(self, capacity, heads, max_rows=1024):
        assert capacity > 0 and heads > 0 and max_rows > 0
        self.max_rows = max_rows
        self.capacity, self.heads = capacity, heads
        self.cache = OrderedDict()

    def apply(self, rows, derive, emit, counts=None):
        c = Counts() if counts is None else counts
        cache = self.cache
        victims, pending = {}, {}
        absent, waiting = object(), object()
        out = [None] * len(rows)
        # Even boxed indices in unfinished output slots have a fixed bound.
        stop = self.max_rows
        limit = self.heads if cache else min(self.capacity, self.heads)

        def commit():
            # Free slots before materializing any pending payloads.
            c.windows += 1
            c.maps += len(victims) + 2 * len(pending)  # clears and iteration
            victims.clear()
            for key, tail in pending.items():
                value = derive(key)
                if key in cache:
                    cache[key] = value  # assignment preserves LRU position
                    c.maps += 1
                c.maps += 1
                while tail is not None:
                    prev = out[tail]
                    out[tail] = emit(value, rows[tail][1])
                    tail = prev
                del value
            pending.clear()

        for i, (key, arg) in enumerate(rows):
            if i == stop:
                if pending:
                    commit()
                    limit = self.heads
                stop += self.max_rows
            value = cache.get(key, absent)
            c.maps += 1
            if value is absent:
                value = victims.pop(key, waiting)
                c.maps += 1
                if value is waiting and len(pending) == limit:
                    c.maps += 1
                    if key not in pending:
                        # This row starts the next window. Do not evict its
                        # predecessor's last useful value before committing.
                        commit()
                        limit = self.heads
                if len(cache) == self.capacity:
                    old_key, old = cache.popitem(last=False)
                    c.maps += 1
                    if old is not waiting:
                        victims[old_key] = old
                        c.maps += 1
                        c.peak_victims = max(c.peak_victims, len(victims))
                    del old
                cache[key] = value
            else:
                cache.move_to_end(key)
            c.maps += 1
            if value is waiting:
                # A missing value may have lost its LRU slot. Its chain lives on.
                out[i] = pending.get(key)
                pending[key] = i
                c.maps += 2
                c.links += 1
                c.peak_heads = max(c.peak_heads, len(pending))
            else:
                out[i] = emit(value, arg)
        if pending:
            commit()
        return out


def applications():
    # Immutable snapshots built once for all methods.
    tiles = tuple(bytes((i * (t + 3) + i // 7 + t) % 256 for i in range(256))
                  for t in range(96))

    def histogram(tile):
        bins = [0] * 64
        for pixel in tiles[tile]:
            bins[pixel // 4] += 1
        for i in range(1, 64):
            bins[i] += bins[i - 1]
        return tuple(bins)

    network = tuple(((i + 1) % 96, (i + 13) % 96, (5 * i + 7) % 96)
                    for i in range(96))

    def distances(source):
        dist = [-1] * len(network)
        dist[source] = 0
        queue = [source]
        for node in queue:
            for other in network[node]:
                if dist[other] == -1:
                    dist[other] = dist[node] + 1
                    queue.append(other)
        return tuple(dist)

    lines = tuple(f"line {i} item-{(i * 13) % 64:02d} item-{i % 64:02d}"
                  for i in range(256))

    def postings(term):
        return tuple(i for i, line in enumerate(lines) if term in line)

    def excerpt(matches, arg):
        return tuple(i for i in matches if arg <= i < arg + 64)

    # Different threshold, destination or excerpt for different outputs.
    yield "tiles", histogram, lambda hist, a: hist[a], [
        [(i, (p + i) % 64) for i in range(33)] for p in range(12)]
    yield "routes", distances, lambda d, a: d[a], [
        [(i, (i + 11 * p + j) % 96) for j in range(6) for i in range(80)]
        for p in range(8)]
    yield "search", postings, excerpt, [
        [(f"item-{i:02d}", p * 11) for i in range(12 - p, 44 - p)]
        for p in range(12)]
    yield "cycle", histogram, lambda hist, a: hist[a], [
        [(i, j) for j in range(8) for i in range(81)]]
    yield "fresh", lambda k: 2 * k, lambda v, a: v + a, [
        [(p * 64 + i, p) for i in range(64)] for p in range(6)]


def demo():
    print("case method rows derives maps links commits peak_heads peak_victims")
    for name, derive, emit, batches in applications():
        expected = [direct(rows, derive, emit) for rows in batches]
        n = sum(map(len, batches))
        print(name, "direct", n, n, 0, 0, 0, 0, 0)
        methods = [("LRU32", LRU(32)), ("LRU64", LRU(64)),
                   ("LRU80", LRU(80)), ("D32/48", Deferred(32, 48))]
        if name == "cycle":
            methods.append(("D32/49", Deferred(32, 49)))
        for label, method in methods:
            c = Counts()
            calls = 0

            def counted(key):
                nonlocal calls
                calls += 1
                return derive(key)

            got = [method.apply(rows, counted, emit, c) for rows in batches]
            assert got == expected
            print(name, label, n, calls, c.maps, c.links, c.windows,
                  c.peak_heads, c.peak_victims)


if __name__ == "__main__":
    demo()
