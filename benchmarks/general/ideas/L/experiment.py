"""Incremental integer pipelines with subscriptions to observed input intervals."""

from collections import Counter
from heapq import heapify, heappop, heappush
from math import inf


class _Read:
    """Only these three observations are available to a pure stage."""

    __slots__ = ("_v", "_work", "seen", "_precise")

    def __init__(self, values, mode, work):
        self._v = values
        self._work = work
        self.seen = None if mode == "direct" else {}
        self._precise = mode not in ("direct", "readers")

    def _note(self, i, lower=0, upper=0):
        self._work["reads"] += 1
        if self.seen is None:
            return
        if lower == upper:
            self.seen[i] = ()  # a singleton needs no interval index
            return
        # Store (-lower, upper) so both directions can use min-heaps.
        edge = self.seen.get(i)
        if edge is None:
            self.seen[i] = (-lower, upper)
        elif edge:
            self._work["intersections"] += 1
            a, b = min(-lower, edge[0]), min(upper, edge[1])
            self.seen[i] = () if -a == b else (a, b)

    def get(self, i):
        self._note(i)
        return self._v[i]

    def ge(self, i, cutoff):
        yes = self._v[i] >= cutoff
        if not self._precise:
            self._note(i)
        elif yes:
            self._note(i, cutoff, inf)
        else:
            self._note(i, -inf, cutoff - 1)
        return yes

    def bucket(self, i, width, origin=0):
        q = (self._v[i] - origin) // width
        if self._precise:
            lo = origin + width * q
            self._note(i, lo, lo + width - 1)
        else:
            self._note(i)
        return q


class _Subscribers:
    __slots__ = ("exact", "ranges", "indexed", "heaps")

    def __init__(self, indexed):
        self.exact = set()
        self.ranges = {}
        self.indexed, self.heaps = indexed, None

    def add(self, node, edge, w):
        w["adds"] += 1
        if not edge:
            self.exact.add(node)
            return
        self.ranges[node] = edge
        if self.indexed and self.heaps is None and len(self.ranges) > 1:
            self._rebuild(w)  # a solitary reader cannot benefit from a heap
        elif self.heaps:
            for heap, limit in zip(self.heaps, edge):
                if limit != inf:
                    heappush(heap, (limit, node))
                    w["end_push"] += 1

    def drop(self, node, edge, w):
        w["drops"] += 1
        if not edge:
            self.exact.remove(node)
            if not self.exact:
                self.exact.clear()
            return
        del self.ranges[node]
        if not self.ranges:
            self.ranges.clear()
        # Retire heap entries lazily but cap storage even on a dormant channel.
        if self.heaps and (not self.ranges or
                           sum(map(len, self.heaps)) > 4 * len(self.ranges) + 8):
            self._rebuild(w)

    def _rebuild(self, w):
        w["rebuilds"] += 1
        w["rebuild_old"] += sum(map(len, self.heaps or ()))
        if not self.ranges:
            self.heaps = None
            return
        self.heaps = ([], [])
        for side, heap in enumerate(self.heaps):
            w["rebuild_checks"] += len(self.ranges)
            heap.extend((g[side], u) for u, g in self.ranges.items() if g[side] != inf)
            heapify(heap)
            w["rebuild_new"] += len(heap)

    def affected(self, old, new, w):
        w["visits"] += len(self.exact)
        yield from self.exact
        if not self.ranges:
            return
        side = int(new > old)
        point = new if side else -new
        if not self.heaps:
            w["visits"] += len(self.ranges)
            for node, edge in self.ranges.items():
                if point > edge[side]:
                    yield node
            return

        heap = self.heaps[side]
        while heap:
            w["visits"] += 1
            if point <= heap[0][0]:
                break
            limit, node = heappop(heap)
            w["end_pop"] += 1
            current = self.ranges.get(node)
            if current and current[side] == limit:
                yield node
            else:
                w["stale"] += 1


class Pipeline:
    """Fixed topological order. Channels are sources followed by stage results."""

    def __init__(self, initial, stages, mode="indexed"):
        if mode not in ("direct", "readers", "test", "indexed", "adaptive"):
            raise ValueError(mode)
        self.mode = mode
        self.stages = tuple(stages)
        self.base = len(initial)
        self.v = list(initial) + [0] * len(self.stages)
        self.work = Counter()
        self.dense, self.delay, self.wait = 0, 4, 0
        self.users = None
        if mode != "direct":
            self._subscribe()
        for q in range(self.base, len(self.v)):
            self.v[q] = self._run(q)

    def _subscribe(self):
        indexed = self.mode in ("indexed", "adaptive")
        self.users = [_Subscribers(indexed) for _ in self.v]
        self.deps = [{} for _ in self.v]
        self.pending = [False] * len(self.v)
        self.work["built_channels"] += len(self.v)

    def _run(self, q):
        w = self.work
        w["calls"] += 1
        read = _Read(self.v, self.mode if self.users is not None else "direct", w)
        result = self.stages[q - self.base](read)
        if self.users is not None:
            old, new = self.deps[q], read.seen
            w["edge_checks"] += len(old) + len(new)
            for p, guard in old.items():
                if new.get(p) != guard:
                    self.users[p].drop(q, guard, w)
            for p, guard in new.items():
                if old.get(p) != guard:
                    self.users[p].add(q, guard, w)
            self.deps[q] = new
        return result

    def _publish(self, p, value, queue):
        old = self.v[p]
        if value == old:
            return False
        self.v[p] = value
        self.work["source_changes" if p < self.base else "stage_changes"] += 1
        if self.users is not None:
            for q in self.users[p].affected(old, value, self.work):
                self.work["offers"] += 1
                if not self.pending[q]:
                    self.pending[q] = True
                    heappush(queue, q)
                    self.work["queued"] += 1
        return True

    def retained(self):
        """Count live read edges and resident endpoint entries, outside the hot path."""
        if self.users is None:
            return 0, 0
        return (sum(map(len, self.deps)),
                sum(len(h) for u in self.users for h in (u.heaps or ())))

    def apply(self, edits, requests):
        queue = []
        changed = False
        self.work["source_checks"] += len(edits)
        for i, x in edits.items():
            changed |= self._publish(i, x, queue)
        indexed_batch = self.users is not None
        if changed and not indexed_batch:
            if self.mode == "adaptive":
                self.wait -= 1
                if self.wait == 0:
                    self._subscribe()  # this full pass builds fresh certificates
            for q in range(self.base, len(self.v)):
                self.v[q] = self._run(q)
        done = 0
        while queue:
            q = heappop(queue)
            self.pending[q] = False
            self._publish(q, self._run(q), queue)
            done += 1
        self.work["output_checks"] += done

        # Two dense updates trigger a direct interval. A sparse probe resets it.
        if self.mode == "adaptive" and changed and indexed_batch and self.stages:
            if 4 * done >= 3 * len(self.stages):
                self.dense += 1
            else:
                self.dense, self.delay = 0, 4
            if self.dense == 2:
                edges, ends = self.retained()
                self.work.update(released_channels=len(self.v), released_edges=edges,
                                 released_ends=ends)
                self.users = self.deps = self.pending = None
                self.dense, self.wait, self.delay = 0, self.delay, min(64, 2 * self.delay)
        self.work["returned"] += len(requests)
        return tuple(map(self.v.__getitem__, requests))


def _builder(initial):
    stages = []

    def add(stage):
        stages.append(stage)
        return len(initial) + len(stages) - 1

    return stages, add


def _lines(r, title, inset):
    width = r.get(title)
    if r.ge(0, width + inset):
        return 1
    return 2 if r.ge(0, (width + 1) // 2 + inset) else 3


def layout():
    # Card width, then title advances. Rows of three share their tallest card.
    initial = (300,) + tuple(180 + (i * 137) % 750 for i in range(144))
    stages, add = _builder(initial)
    heights, bottoms = [], []
    for i in range(144):
        lines = add(lambda r, i=i: _lines(r, i + 1, 12 + 4 * (i % 4)))
        heights.append(add(lambda r, q=lines: 44 + 18 * r.get(q)))
    for j in range(0, 144, 3):
        group = tuple(heights[j:j + 3])
        tallest = add(lambda r, row=group: max(map(r.get, row)))
        previous = bottoms[-1] if bottoms else None
        bottoms.append(add(lambda r, h=tallest, p=previous:
                           8 + r.get(h) + (r.get(p) if p is not None else 0)))
    edits = [{0: 300 + t} for t in range(1, 97)]
    for t in range(17, 97, 17):
        edits[t - 1][1 + t % 144] = 900 - 4 * t
    return initial, stages, edits, tuple(heights + bottoms)


def _cases_needed(r, item, capacity):
    stock = r.get(item)
    if not r.ge(0, stock + 1):
        return 0
    return r.bucket(0, capacity, stock - capacity + 1)


def cartons(pattern="sparse"):
    # Replenish to a common target. Suppliers ship multiples of several cartons.
    initial = (400 if pattern == "sparse" else 800,) + tuple(
        160 + (i * 79) % 420 for i in range(144))
    stages, add = _builder(initial)
    orders, volumes, bins = [], [], []
    for i in range(144):
        needed = add(lambda r, i=i: _cases_needed(r, i + 1, 6 + i % 19))
        order = add(lambda r, q=needed, m=1 + i % 4: m * r.bucket(q, m, 1 - m))
        orders.append(order)
        volumes.append(add(lambda r, q=order, w=2 + i % 5: w * r.get(q)))
    for j in range(0, 144, 12):
        route = tuple(volumes[j:j + 12])
        total = add(lambda r, v=route: sum(map(r.get, v)))
        bins.append(add(lambda r, q=total: r.bucket(q, 80, -79)))
    fleet = add(lambda r, ids=tuple(bins): sum(map(r.get, ids)))
    edits = []
    for t in range(1, 97):
        if pattern == "sparse":
            change = {0: 400 + min(t, 96 - t)}
            if not t % 11:
                change[1 + (17 * t) % 144] = 250 + t
        elif pattern == "early" and t > 2:
            change = {0: 800 + t - 2}
        else:
            change = {0: 1600 if t % 2 else 800}
        edits.append(change)
    return initial, stages, edits, tuple(orders + bins + [fleet])


def _active(r, i):
    start = r.get(1 + i)
    if not r.ge(0, start):
        return 0
    return 0 if r.ge(0, start + r.get(145 + i)) else 1 + i


def _first(r, ids):
    for q in ids:
        value = r.get(q)
        if value:
            return value
    return 0


def captions():
    # Playhead, cue starts, durations, then text IDs. Later entries take priority.
    initial = ((0,) + tuple(24 * (i // 12) + 7 * i % 21 for i in range(144))
               + tuple(12 + 31 * i % 41 for i in range(144)) + tuple(range(100, 244)))
    stages, add = _builder(initial)
    active = [add(lambda r, i=i: _active(r, i)) for i in range(144)]
    labels = []
    for i in range(12):
        priority = tuple(reversed(active[i::12]))
        winner = add(lambda r, ids=priority: _first(r, ids))
        labels.append(add(lambda r, q=winner: r.get(288 + k) if (k := r.get(q)) else 0))
    edits = [{0: 3 * t} for t in range(1, 97)]
    edits[45][0] = 36  # seek back, then resume the full traversal
    for t in range(13, 97, 13):
        edits[t - 1][289 + t % 48] = 500 + t
    for t in (29, 63, 86):
        edits[t - 1][145 + t % 48] = 33
    return initial, stages, edits, tuple(labels)


def samples():
    yield "layout", layout()
    yield "cartons", cartons()
    yield "captions", captions()
    yield "shocks", cartons("shocks")
    yield "early", cartons("early")


def replay(sample, mode):
    initial, stages, edits, requests = sample
    pipeline = Pipeline(initial, stages, mode)
    answers = [pipeline.apply({}, requests)]
    setup = pipeline.work.copy()
    setup["edges"], setup["ends"] = pipeline.retained()
    pipeline.work.clear()
    answers.extend(pipeline.apply(change, requests) for change in edits)
    updates = pipeline.work
    updates["edges"], updates["ends"] = pipeline.retained()
    return answers, setup, updates


def demo():
    # Logical counts. Detailed counters can also be read from replay().
    fields = ("calls", "reads", "intersections", "source_checks", "source_changes",
              "stage_changes", "visits", "edge_checks", "adds", "drops", "end_push",
              "end_pop", "stale", "rebuilds", "rebuild_checks", "rebuild_old",
              "rebuild_new", "offers", "queued", "output_checks", "returned",
              "edges", "ends", "built_channels", "released_channels",
              "released_edges", "released_ends")
    print("case mode phase", *fields)
    for name, sample in samples():
        baseline = None
        for mode in ("direct", "readers", "test", "indexed", "adaptive"):
            answers, setup, updates = replay(sample, mode)
            if baseline is None:
                baseline = answers
            assert answers == baseline, (name, mode)
            for phase, counts in (("setup", setup), ("edits", updates)):
                print(name, mode, phase, *(counts[k] for k in fields))


if __name__ == "__main__":
    demo()
