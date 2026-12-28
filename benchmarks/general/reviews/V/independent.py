"""Incremental stable rankings. All methods return the full ordered key tuple."""

from dataclasses import dataclass
from itertools import product
from random import Random


@dataclass
class Work:
    source: int = 0       # exact slot tests
    edits: int = 0        # discovered source indices
    gates: int = 0        # instructions constructed
    rows: int = 0         # retained intermediate value slots allocated
    buckets: int = 0      # lists for scalar fan-out
    links: int = 0        # reverse entries, or owner slots for paired gates
    flags: int = 0        # initialized scheduling slots
    visits: int = 0       # traversed reverse entries / owner reads
    queued: int = 0       # unique sparse gates
    calls: int = 0        # gate evaluations, including full passes
    compare: int = 0      # ordering comparisons, all algorithms
    tests: int = 0        # output equality checks
    pushes: int = 0       # changed outputs appended
    writes: int = 0       # row writes or sorted list placements and slice copies
    publish: int = 0      # references copied into ordered answers
    sort_items: int = 0   # keys sent through built-in sorting


def _low(x, y):
    return (min(x, y),)


def _high(x, y):
    return (max(x, y),)


def _both(x, y):
    return (x, y) if x < y else (y, x)


def network(n, paired, w):
    """Build a bitonic sorter. Each pair sends its lower key to a."""
    assert n >= 2 and n & (n - 1) == 0
    layers = []
    size = 2
    while size <= n:
        step = size // 2
        while step:
            layer = []
            for i in range(n):
                j = i ^ step
                if i < j:
                    a, b = (j, i) if i & size else (i, j)
                    if paired:
                        layer.append((a, b, (a, b), _both))
                    else:
                        layer.append((a, b, (a,), _low))
                        layer.append((a, b, (b,), _high))
            w.gates += len(layer)
            layers.append(tuple(layer))
            step //= 2
        size *= 2
    return tuple(layers)


def _discover(old, source, w):
    w.source += len(source)
    indices = [i for i, value in enumerate(source) if value != old[i]]
    w.edits += len(indices)
    return indices


def _publish(row, w):
    w.publish += len(row)
    return tuple(row)


class Layers:
    """Immutable fixed plan, one writable row per layer, one published answer."""

    def __init__(self, n, paired):
        self.w = Work()
        self.paired = paired
        self.plan = network(n, paired, self.w)
        self.rows = [[None] * n for _ in self.plan]
        self.w.rows = n * len(self.plan)
        self.reverse = []
        self.previous = None

    def _queue(self, level, layer, changed):
        w = self.w
        if level == len(self.reverse):
            n = len(self.previous)
            if self.paired:
                # The paired plan partitions the input row. Each slot has one owner.
                links = [None] * n
                for k, (a, b, _, _) in enumerate(layer):
                    links[a] = links[b] = k
            else:
                links = [[] for _ in range(n)]
                w.buckets += n
                for k, (a, b, _, _) in enumerate(layer):
                    links[a].append(k)
                    links[b].append(k)
            w.links += 2 * len(layer)
            w.flags += len(layer)
            self.reverse.append((links, [False] * len(layer)))

        links, marked = self.reverse[level]
        todo = []
        for i in changed:
            if self.paired:
                k = links[i]
                w.visits += 1
                if not marked[k]:
                    marked[k] = True
                    todo.append(k)
            else:
                for k in links[i]:
                    w.visits += 1
                    if not marked[k]:
                        marked[k] = True
                        todo.append(k)
        w.queued += len(todo)
        for k in todo:
            marked[k] = False
        return todo

    def apply(self, source):
        w = self.w
        changed = None
        if self.previous is not None:
            changed = _discover(self.previous, source, w)
            if not changed:
                return self.answer
        self.previous = source
        previous = source
        for level, layer in enumerate(self.plan):
            row = self.rows[level]
            if changed is None or len(changed) == len(previous):
                todo = range(len(layer))
                changed = None  # direct suffix
            else:
                todo = self._queue(level, layer, changed)
                changed = []
            for k in todo:
                a, b, targets, op = layer[k]
                result = op(previous[a], previous[b])
                w.calls += 1
                w.compare += 1
                for j, value in zip(targets, result):
                    if changed is not None:
                        w.tests += 1
                        if value == row[j]:
                            continue
                        changed.append(j)
                        w.pushes += 1
                    row[j] = value
                    w.writes += 1
            if changed is not None and not changed:
                return self.answer
            previous = row
        self.answer = _publish(previous, w)
        return self.answer


class _Counted:
    """Instrumentation only. The production operation is sorted(source)."""

    __slots__ = ("value", "w")

    def __init__(self, value, w):
        self.value = value
        self.w = w

    def __lt__(self, other):
        self.w.compare += 1
        return self.value < other.value


def _sort(source, w):
    w.sort_items += len(source)
    w.writes += len(source)
    return sorted(source, key=lambda value: _Counted(value, w))


def _lower(row, value, lo, hi, w):
    while lo < hi:
        mid = (lo + hi) // 2
        w.compare += 1
        if row[mid] < value:
            lo = mid + 1
        else:
            hi = mid
    return lo


class Relocate:
    """Maintain sorted keys. Binary search bounds a single contiguous rotation."""

    def __init__(self):
        self.w = Work()
        self.previous = None

    def apply(self, source):
        w = self.w
        if self.previous is None:
            self.row = _sort(source, w)
        else:
            changed = _discover(self.previous, source, w)
            if not changed:
                return self.answer
            row = self.row
            if 8 * len(changed) >= len(row):
                self.row = _sort(source, w)
            else:
                for i in changed:
                    old, new = self.previous[i], source[i]
                    pos = _lower(row, old, 0, len(row), w)
                    w.compare += 1
                    dest = pos
                    if new < old:
                        if pos:
                            w.compare += 1
                            if new < row[pos-1]:
                                dest = _lower(row, new, 0, pos-1, w)
                                row[dest+1:pos+1] = row[dest:pos]
                    elif pos+1 < len(row):
                        w.compare += 1
                        if row[pos+1] < new:
                            dest = _lower(row, new, pos+2, len(row), w) - 1
                            row[pos:dest] = row[pos+1:dest+1]
                    row[dest] = new
                    w.writes += 1 + 2 * abs(dest - pos)
        self.previous = source
        self.answer = _publish(self.row, w)
        return self.answer


def _jobs(case, seed, n):
    rng = Random(seed)
    order = list(range(n))
    rng.shuffle(order)
    scores = [0] * n
    for rank, i in enumerate(order):
        scores[i] = rank * 64 if case in ("local", "far") else rng.randrange(16)
    for t in range(33):
        if t:
            i = rng.randrange(n)
            if case == "local":
                scores[i] += 1
            elif case == "far":
                scores[order[t-1]] = (n+t) * 64
            elif case == "ties":
                scores[i] = (scores[i] + rng.randrange(1, 16)) % 16
            else:
                scores = [(s + rng.randrange(1, 16)) % 16 for s in scores]
        yield tuple(score*n + i for i, score in enumerate(scores))


def _verify(n, jobs):
    raw = Work()
    engines = (Relocate(), Layers(n, False), Layers(n, True))
    saved = []
    for source in jobs:
        reference = _publish(_sort(source, raw), raw)
        replies = tuple(e.apply(source) for e in engines)
        assert all(reply == reference for reply in replies)
        saved.append((reference, replies))
    work = (raw,) + tuple(e.w for e in engines)
    del engines
    assert all(a == b == c == ref for ref, (a, b, c) in saved)
    scalar, pair = work[2:]
    assert scalar.calls == 2 * pair.calls and scalar.visits == 2 * pair.visits
    assert scalar.tests == pair.tests and scalar.writes == pair.writes
    return work


def _mixed():
    rng = Random(17041)
    scores = [0] * 64
    for count in (0, 1, 7, 8, 2, 64, 3, 0) * 8:
        for i in rng.sample(range(64), count):
            scores[i] += rng.choice((-2, -1, 1, 2))
        yield tuple(score*64 + i for i, score in enumerate(scores))


def main():
    print("case method", *vars(Work()))
    for case, seed in (("local", 17011), ("ties", 17021), ("far", 17027), ("dense", 17033)):
        work = _verify(128, _jobs(case, seed, 128))
        for label, w in zip(("sort", "move", "scalar", "pair"), work):
            print(case, label, *vars(w).values())
    _verify(8, (tuple(x*8 + i for i, x in enumerate(scores))
                for scores in product(range(2), repeat=8)))
    _verify(64, _mixed())
    # Include sparse simultaneous edits, duplicates and reversions.
    a = tuple(range(32))
    b = tuple(i + (96 if i == 1 else -64 if i == 30 else 0) for i in a)
    _verify(32, (a, b, b, a, a, b, a))
    print("Full ordered replies and saved replies passed.")


if __name__ == "__main__":
    main()
