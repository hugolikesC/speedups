"""Bounded reuse for pure functions of indexed integer records."""

from collections import Counter, OrderedDict
from operator import itemgetter


_PATHS = 2
_CAPACITY = 64
_READS = 8
_MISSING = object()


class _Trace:
    __slots__ = ("row", "path", "audit")

    def __init__(self, row, audit):
        self.row = row
        self.path = []
        self.audit = audit

    def __getitem__(self, key):
        if self.audit is not None:
            self.audit["forwarded"] += 1
        if len(self.path) <= _READS:  # One overflow marker, then stop appending.
            self.path.append(key)
        return self.row[key]


def _empty_key(row):
    return ()


class Reuse:
    """Decorate a pure f(row). Only row[i] reads of fixed-width int tuples."""

    def __init__(self, fn, audit=None):
        self.fn = fn
        self.paths = OrderedDict()
        self.size = 0
        self.failures = self.skip = 0
        self.audit = audit

    def __call__(self, row):
        audit = self.audit
        if self.skip:
            self.skip -= 1
            if audit is not None:
                audit["bypass"] += 1
            return self.fn(row)

        for path, (project, table) in self.paths.items():
            if audit is not None:
                audit["probes"] += 1
                audit["fields"] += len(path)
            found = table.get(project(row), _MISSING)
            if found is not _MISSING:
                self.failures = 0
                return found

        trace = _Trace(row, audit)
        result = self.fn(trace)
        self.failures += 1
        if self.failures == 32:
            self.failures = 0
            self.skip = 96

        if len(trace.path) > _READS:
            if audit is not None:
                audit["wide"] += 1
            return result

        path = tuple(trace.path)
        group = self.paths.get(path)
        if group is None:
            if len(self.paths) == _PATHS:
                _, (_, old) = self.paths.popitem(last=False)
                self.size -= len(old)
                if audit is not None:
                    audit["drops"] += 1
                    audit["evicted"] += len(old)
            project = itemgetter(*path) if path else _empty_key
            group = self.paths[path] = (project, OrderedDict())
            if audit is not None:
                audit["builds"] += 1

        project, table = group
        if self.size == _CAPACITY:
            # One stable path can borrow the entire budget.
            victim = max((t for _, t in self.paths.values()), key=len)
            victim.popitem(last=False)
            if audit is not None:
                audit["evicted"] += 1
        else:
            self.size += 1
        table[project(row)] = result
        if audit is not None:
            audit["stores"] += 1
            audit["write_fields"] += len(path)
        return result


def direct(fn, rows):
    return tuple((r[0], fn(r)) for r in rows)


def keyed(fn, rows, key):
    """Same total capacity, with a caller-supplied key and one FIFO."""
    memo = OrderedDict()
    output = []
    for row in rows:
        k = key(row)
        result = memo.get(k, _MISSING)
        if result is _MISSING:
            result = fn(row)
            if len(memo) == _CAPACITY:
                memo.popitem(last=False)
            memo[k] = result
        output.append((row[0], result))
    return tuple(output)


def applications():
    # The immutable tables are shared by all implementations.
    rates = tuple((30 + i * 17 % 83, 1 + i * 7 % 19, 1 + i * 3 % 11)
                  for i in range(64))
    texts = tuple(tuple(1 + (i * 7 + t * (i % 5)) % 12 for i in range(48))
                  for t in range(4))
    samples = tuple(tuple((i * (s + 5) + i // 7) % 29 for i in range(96))
                    for s in range(8))

    def quote(row):
        zone, weight = row[1], row[2]
        return min(base + zone * distance + weight * unit
                   for base, distance, unit in rates)

    def wrap(row):
        widths, limit = texts[row[1]], row[2]
        breaks = []
        used = 0
        for i, width in enumerate(widths):
            if used and used + 1 + width > limit:
                breaks.append(i)
                used = 0
            used += width + bool(used)
        return tuple(breaks)

    def streak(row):
        # Only the selected channel participates in this panel.
        stream = samples[row[2 + row[1]]]
        best = run = 0
        for value in stream:
            run = run + 1 if value > 12 else 0
            if run > best:
                best = run
        return best

    def pair(r):
        return r[1], r[2]

    def channel(r):
        which = r[1]
        return which, r[2 + which]

    ids = range(512)
    orders = tuple((i, 1 + i % 4, 1 + i // 4 % 4) for i in ids)
    yield "quote", quote, orders, pair, 64
    yield "wrap", wrap, tuple((i, i % 4, 22 + i // 4 % 3) for i in ids), pair, 48
    panels = tuple((i, i % 2, i // 2 % 8 if i % 2 == 0 else i // 16 % 8,
                    i // 2 % 8 if i % 2 else i // 16 % 8) for i in ids)
    yield "streak", streak, panels, channel, 96
    mixed = tuple((i, zone, weight if i % 5 else i + 5)
                  for i, zone, weight in orders)
    yield "mixed", quote, mixed, pair, 64
    yield "unique", quote, tuple((i, 1, i + 1) for i in ids), pair, 64
    yield "cheap", lambda r: r[1] + r[2], orders, pair, 0
    yield "churn", lambda r: r[2 + r[1]], tuple(
        (i, i % 3, 7, 8, 9) for i in ids), channel, 0
    yield "wide", lambda r: sum(r[k] for k in range(1, 10)), tuple(
        (i,) + tuple(range(9)) for i in ids), lambda r: r[1:], 9
    yield "replay", quote, orders[:16] * 32, pair, 64


def measure(fn, rows, manual):
    calls = 0

    def counted(row):
        nonlocal calls
        calls += 1
        return fn(row)

    reference = direct(counted, rows)
    counts = [calls]
    for key in (lambda row: row, lambda row: row[1:], manual):
        calls = 0
        actual = keyed(counted, rows, key)
        assert actual == reference
        counts.append(calls)
    calls = 0
    stats = Counter()
    reuse = Reuse(counted, stats)
    actual = direct(reuse, rows)
    counts.append(calls)
    unaudited = direct(Reuse(fn), rows)
    assert actual == reference == unaudited
    assert calls == stats["bypass"] + stats["stores"] + stats["wide"]
    retained = sum(len(table) for _, table in reuse.paths.values())
    assert retained == reuse.size == stats["stores"] - stats["evicted"] <= _CAPACITY
    return counts, stats


def main():
    fields = ("probes", "fields", "forwarded", "stores", "write_fields",
              "builds", "drops", "evicted", "wide", "bypass")
    print("case rows direct whole drop_id manual auto direct_visits auto_visits", *fields)
    for name, fn, rows, manual, units in applications():
        counts, stats = measure(fn, rows, manual)
        print(name, len(rows), *counts, counts[0] * units, counts[-1] * units,
              *(stats[k] for k in fields))


if __name__ == "__main__":
    main()
