"""Ordered sensor summaries. The live result budget is one value per slot."""

from dataclasses import dataclass
from itertools import combinations
from random import Random


@dataclass
class Work:
    groups: int = 0
    tests: int = 0
    edits: int = 0
    builds: int = 0
    stores: int = 0
    drops: int = 0
    bypass: int = 0
    slices: int = 0
    cuts: int = 0
    holds: int = 0


def summary(i, samples, limit):
    return i, limit, sum(v >= limit for v in samples)


class Direct:
    def __init__(self, rows, channels):
        self.rows, self.c = rows, channels
        self.capacity = len(rows) // channels
        self.w = Work()

    def make(self, i, limit):
        self.w.builds += 1
        return summary(i, self.rows[i], limit)

    def apply(self, limits, n):
        out = [None] * n
        for g in range(min(self.c, n)):
            self.w.groups += 1
            limit = limits[g]
            for i in range(g, n, self.c):
                out[i] = self.make(i, limit)
        return tuple(out)


class Runs(Direct):
    """Reimplement the original stack on equal-width interleaved channels."""

    guard = False

    def __init__(self, rows, channels):
        super().__init__(rows, channels)
        self.stack = [[] for _ in range(channels)]
        self.pending = [False] * channels
        self.values = [None] * len(rows)

    def refresh(self, g, limit, k):
        stack, lo = self.stack[g], 0
        while True:
            if stack:
                end, old = stack[-1]
                self.w.tests += 1
                if old == limit:
                    if end >= k:
                        return True
                    lo = end
                    stack.pop()
                    self.w.edits += 1
                    continue
                if self.guard and not self.pending[g] and lo == 0 and len(stack) == 1:
                    return False
            else:
                end = self.capacity
            for j in range(lo, min(k, end)):
                i = g + j * self.c
                self.w.drops += self.values[i] is not None
                self.values[i] = self.make(i, limit)
                self.w.stores += 1
            if not stack or end > k:
                stack.append((k, limit))
                self.w.edits += 1
                return True
            lo = end
            stack.pop()
            self.w.edits += 1

    def apply(self, limits, n):
        held = []
        for g in range(min(self.c, n)):
            self.w.groups += 1
            limit = limits[g]
            k = 1 + (n - g - 1) // self.c
            accepted = self.refresh(g, limit, k)
            if self.guard:
                self.pending[g] = not accepted
            if not accepted:
                held.append((g, limit))
                self.w.holds += 1
        out = self.values[:n]
        for g, limit in held:
            for i in range(g, n, self.c):
                out[i] = self.make(i, limit)
                self.w.bypass += 1
        return tuple(out)


class Guarded(Runs):
    guard = True


class Recent(Direct):
    """Up to two prefix vectors per channel, sharing one channel's capacity."""

    protect = False

    def __init__(self, rows, channels):
        super().__init__(rows, channels)
        self.banks = [[] for _ in range(channels)]
        self.previous = [0] * channels

    def select(self, bank, limit):
        if bank:
            self.w.tests += 1
            if bank[-1][0] == limit:
                return False
        row = []
        if len(bank) == 2:
            old, row = bank.pop(0)
            self.w.edits += 1
            self.w.tests += 1
            if old != limit:
                self.w.drops += len(row)
                row = []
        bank.append((limit, row))
        self.w.edits += 1
        return True

    def apply(self, limits, n):
        out = [None] * n
        for g in range(min(self.c, n)):
            self.w.groups += 1
            limit = limits[g]
            k = 1 + (n - 1 - g) // self.c
            bank = self.banks[g]
            changed = self.select(bank, limit)
            row = bank[-1][1]
            other = bank[0][1] if len(bank) == 2 else ()
            keep = 0
            if self.protect and changed:
                keep = min(len(other), self.previous[g])
            take = min(k, self.capacity - keep)
            if len(other) + take > self.capacity:
                cut = self.capacity - take
                self.w.drops += len(other) - cut
                self.w.cuts += 1
                del other[cut:]
            for j in range(len(row), take):
                row.append(self.make(g + j * self.c, limit))
                self.w.stores += 1
            assert len(row) + len(other) <= self.capacity
            if len(row) == take:
                out[g:g + take * self.c:self.c] = row
            else:
                out[g:g + take * self.c:self.c] = row[:take]
                self.w.slices += take
            for j in range(take, k):
                i = g + j * self.c
                out[i] = self.make(i, limit)
                self.w.bypass += 1
            if self.protect:
                self.previous[g] = k
        return tuple(out)


class Reserve(Recent):
    """On a switch protect the last key's recently requested resident prefix."""

    protect = True


def traces(seed, c, size):
    rng = Random(seed)
    low = tuple(30 + rng.randrange(50) for _ in range(c))
    high = tuple(150 + rng.randrange(50) for _ in range(c))
    for title, lower, upper in (("short", 25, 46), ("mixed", 30, 81)):
        modes = list(low)
        requests = []
        for _ in range(48):
            for g in rng.sample(range(c), 1 + rng.randrange(3)):
                modes[g] = high[g] if modes[g] == low[g] else low[g]
            n = rng.randrange(size * lower // 100, size * upper // 100)
            requests.append((tuple(modes), n))
        yield title, requests

    a, b = (rng.randrange(5 * size // 8, 7 * size // 8) for _ in range(2))
    yield "alternating", [(low, a), (high, b)] * 24
    yield "pairs", [(tuple(base + t for base in low), a)
                    for t in range(24) for _ in range(2)]
    yield "fresh", [(tuple(base + t for base in low), b) for t in range(48)]


def compare(rows, c, requests, name=None, seed=None):
    answers = None
    for cls in (Direct, Runs, Guarded, Recent, Reserve):
        engine = cls(rows, c)
        saved = [engine.apply(x, n) for x, n in requests]
        w = engine.w
        assert w.groups == sum(min(c, n) for _, n in requests)
        if cls is not Direct:
            assert w.stores + w.bypass == w.builds
        if isinstance(engine, Runs):
            assert w.stores - w.drops == sum(v is not None for v in engine.values)
        if isinstance(engine, Recent):
            assert w.stores - w.drops == sum(len(row) for bank in engine.banks
                                             for _, row in bank)
        del engine
        if answers is None:
            answers = saved
            for (x, n), output in zip(requests, answers):
                assert output == tuple(summary(i, rows[i], x[i % c]) for i in range(n))
        else:
            assert saved == answers
        if name == "alternating" and cls in (Recent, Reserve):
            extra = requests[0][1] + requests[1][1] - len(rows)
            assert w.builds == len(rows) + (47 if cls is Recent else 24) * extra
        if name:
            print(seed, name, cls.__name__, sum(map(len, saved)), w.groups, w.tests,
                  w.edits, w.builds, w.stores, w.drops, w.bypass, w.slices, w.cuts,
                  w.holds)


def offline(capacity, requests):
    """Enumerate even non-prefix retention choices for one tiny channel."""
    costs = {frozenset(): 0}
    for limits, n in requests:
        need = frozenset((i, limits[0]) for i in range(n))
        after = {}
        for saved, cost in costs.items():
            available = saved | need
            total = cost + len(need - saved)
            for size in range(min(capacity, len(available)) + 1):
                for subset in combinations(available, size):
                    kept = frozenset(subset)
                    after[kept] = min(after.get(kept, total), total)
        costs = after
    return min(costs.values())


def tiny_pairs():
    for m in (1, 2, 3):
        for a in range(1, m + 1):
            for b in range(1, m + 1):
                trace = [((1,), a), ((2,), b)] * 3
                cache = Reserve(((1, 2),) * m, 1)
                for x, n in trace:
                    cache.apply(x, n)
                assert offline(m, trace) == cache.w.builds == a + b + 2 * max(0, a + b - m)


def main():
    tiny_pairs()
    print("seed case method items groups tests edits builds stores drops bypass slices cuts holds")
    for seed in (31, 89):
        rng = Random(seed + 1000)
        c = 6
        rows = tuple(tuple(rng.randrange(256) for _ in range(16)) for _ in range(c * 96))
        for name, requests in traces(seed, c, len(rows)):
            compare(rows, c, requests, name, seed)
        for channels in (1, 2, 5):
            small = rows[:7 * channels]
            requests = [(tuple(rng.randrange(4) for _ in range(channels)), n)
                        for _ in range(5) for n in range(len(small), -1, -1)]
            compare(small, channels, requests)
    print("All replies, budgets and alternating counts passed.")


if __name__ == "__main__":
    main()
