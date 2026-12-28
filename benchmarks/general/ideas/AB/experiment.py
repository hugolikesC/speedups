"""Ordered selection over an immutable key column with live row projections."""

from collections import Counter, OrderedDict
from dataclasses import dataclass


def direct(keys, target, visit):
    return [visit(i) for i, key in enumerate(keys) if key == target]


@dataclass(slots=True)
class Span:
    first: int = -1
    last: int = -1
    count: int = 0
    inside: list | None = None


class Selector:
    """Bounded two-touch admission. Call clear() to release the current column."""

    RECENT = 8
    ACTIVE = 4

    def __init__(self, cap=16):
        self.cap = cap
        self.column = None
        self.recent = OrderedDict()
        self.active = OrderedDict()
        self.live = 0
        self.events = Counter()

    def _release(self, span):
        if span.inside is not None:
            self.live -= len(span.inside)
            self.events["freed"] += len(span.inside)

    def clear(self):
        self.events["cleared"] += len(self.recent) + len(self.active)
        for span in self.active.values():
            self._release(span)
        self.recent.clear()
        self.active.clear()
        self.column = None

    def _admit(self, table, limit, key, span):
        if len(table) == limit:
            self._release(table.popitem(last=False)[1])
            self.events["evicted"] += 1
        table[key] = span

    def select(self, keys, target, visit):
        s = self.events
        if self.column is not keys:
            self.clear()
            self.column = keys
            s["bind"] += 1
        span = self.active.get(target)
        if span is not None:
            self.active.move_to_end(target)
            s["hit"] += 1
            return self._repeat(span, target, visit, False)
        span = self.recent.pop(target, None)
        if span is not None:
            self._admit(self.active, self.ACTIVE, target, span)
            s["promote"] += 1
            return self._repeat(span, target, visit, True)

        # The compulsory scan learns endpoints and cardinality, no posting list.
        span = Span()
        out = []
        for i, key in enumerate(keys):
            if key == target:
                if span.count == 0:
                    span.first = i
                span.last = i
                span.count += 1
                out.append(visit(i))
        self._admit(self.recent, self.RECENT, target, span)
        s["miss"] += 1
        s["first_tests"] += len(keys)
        s["learned"] += span.count
        return out

    def _repeat(self, span, target, visit, promote):
        s = self.events
        lo, hi, count = span.first, span.last, span.count
        if not count:
            return []
        if hi - lo + 1 == count:
            return [visit(i) for i in range(lo, hi + 1)]

        out = [visit(lo)]
        needed = count - 2
        if span.inside is not None:
            s["read"] += needed
            out.extend(visit(i) for i in span.inside)
        elif needed:
            width = hi - lo - 1
            # Pay only on a repeat, and only if one more hit can cover
            # storing, reading and eventually releasing the interior positions.
            buy = promote and needed <= self.cap and width >= 3 * needed + 8
            if buy:
                span.inside = []
                s["build"] += 1
            elif promote:
                s["decline"] += 1
            s["inside_tests"] += width
            for i in range(lo + 1, hi):
                if self.column[i] == target:
                    if buy:
                        span.inside.append(i)
                    out.append(visit(i))
            if buy:
                self.live += len(span.inside)
                s["written"] += len(span.inside)
                s["peak"] = max(s["peak"], self.live)
        out.append(visit(hi))
        return out


def traces():
    n = 4096
    base = 1 << 60
    keys = list(range(base, base + n))
    for i in (0, 601, 1800, 2900, n - 1):
        keys[i] = 1
    keys[30:36] = [2] * 6
    keys[100] = keys[3993] = 3
    stable = tuple(keys)
    yield "sparse", ((stable, 1) for _ in range(32))
    yield "mixed", ((stable, k) for r in range(24) for k in (1, 2, 3, base + 200 + r))
    yield "one-off", ((stable, base + 200 + r) for r in range(64))
    yield "relabel", ((stable[r:] + stable[:r], 1) for r in range(16))
    cluster = (1, 2) + (1,) * 13 + tuple(range(base + 15, base + n))
    yield "cluster", ((cluster, 1) for _ in range(12))
    dense = (1, 2) * (n // 2)
    yield "striped", ((dense, 1) for _ in range(12))
    yield "stop-at-two", ((stable, 1) for _ in range(2))
    for k in range(16):
        for start in (0, 1024, 2048, n - 16):
            keys[start + k] = k + 10
    churn = tuple(keys)
    yield "pairs", ((churn, k) for k in range(10, 26) for _ in range(2))


def demonstrate(name, requests):
    bounds, indexed = Selector(0), Selector()
    calls = total = emitted = 0
    for keys, target in requests:
        # A row's public ID and value change even on an index hit.
        def visit(i):
            return (i + calls) % len(keys), (i * 37 + calls) % 1024

        expected = direct(keys, target, visit)
        by_bounds = bounds.select(keys, target, visit)
        by_index = indexed.select(keys, target, visit)
        if by_bounds != expected or by_index != expected:
            raise AssertionError((name, calls, target))
        calls += 1
        total += len(keys)
        emitted += len(expected)

    bounds.clear()
    indexed.clear()
    b, s = bounds.events, indexed.events
    assert indexed.live == 0 and s["written"] == s["freed"]
    assert s["peak"] <= indexed.ACTIVE * indexed.cap
    print(name, "queries", calls, "outputs_each", emitted, "key_tests",
          total, b["first_tests"] + b["inside_tests"], s["first_tests"] + s["inside_tests"])
    print("  indexed", dict(sorted(s.items())))


if __name__ == "__main__":
    for name, requests in traces():
        demonstrate(name, requests)
