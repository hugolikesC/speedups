"""Run alone or pass the reviewed experiment.py to check its TwoTouch too."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


class Prefix:
    """Promote immediately, on revisit, or on revisit with one deferred row."""

    def __init__(self, rows, key, limit, mode="second"):
        self.rows, self.key = rows, key
        self.limit = min(len(rows), limit)
        self.mode = mode
        self.seen = self.ready = self.round = 0
        self.table = {}

    def find(self, wanted):
        if self.ready:
            index = self.table.get(wanted)
            if index is not None:
                return index
        boundary = self.limit if self.mode == "first" else self.seen
        defer = self.mode == "defer" and self.round == 1
        self.round = min(2, self.round + 1)
        ready = self.ready
        result = -1
        for i in range(ready, len(self.rows)):
            value = self.key(self.rows[i])
            matches = value == wanted
            if i < boundary and not (defer and (matches or i + 1 == boundary)):
                self.table.setdefault(value, i)
                ready = i + 1
            if matches:
                result = i
                break
        depth = len(self.rows) if result < 0 else result + 1
        self.seen = max(self.seen, min(self.limit, depth))
        self.ready = ready
        return result


def mixed(rows, key, limit, trit):
    """Supply one independent uniform trit per engine, before seeing queries."""
    return Prefix(rows, key, limit, "first" if trit == 0 else "defer")


class Meter(dict):
    def __init__(self):
        super().__init__()
        self.reads = self.puts = self.gets = 0

    def key(self, row):
        self.reads += 1
        return row[0]

    def get(self, value):
        self.gets += 1
        return super().get(value)

    def setdefault(self, value, index):
        self.puts += 1
        return super().setdefault(value, index)

    def report(self):
        return self.reads, self.puts, self.gets, len(self)


def last_answer(rows, queries, expected):
    meter = Meter()
    for query, answer in zip(queries, expected):
        found = meter.get(query) if meter else None
        if found is None:
            meter.clear()
            found = next((i for i, row in enumerate(rows) if meter.key(row) == query), -1)
            meter.setdefault(query, found)
        assert found == answer
    return meter.report()


def test(target, rows, queries, cap, label=None):
    keys = tuple(row[0] for row in rows)
    expected = tuple(keys.index(q) if q in keys else -1 for q in queries)
    depths = [len(keys) if i == -1 else i + 1 for i in expected]
    direct = sum(depths)
    optimum = min([direct] + [2 * m + len(queries) + sum(max(d - m, 0) for d in depths)
                              for m in range(1, min(cap, len(rows)) + 1)])
    stats = []
    answers = []
    for trit in (None, 0, 1):
        meter = Meter()
        engine = (target(rows, meter.key, cap) if trit is None
                  else mixed(rows, meter.key, cap, trit))
        engine.table = meter
        replies = tuple(engine.find(q) for q in queries)
        assert all(type(i) is int for i in replies) and replies == expected
        answers.append(replies)
        stats.append(meter.report())
        # Exclude these additional stability checks from each reported history.
        assert tuple(engine.find(q) for q in reversed(queries)) == expected[::-1]
        del engine
    assert all(saved == expected for saved in answers)
    original, first, deferred = (sum(s[:3]) for s in stats)
    assert 2 * original <= 3 * optimum
    assert first + 2 * deferred <= 4 * optimum
    if len(depths) >= 2 and cap and rows:
        y = [min(d, cap) for d in depths]
        a, b, *rest = sorted(y, reverse=True)
        tail = direct - sum(y)
        gap = min(y[:2])
        delta = -1
        if any(d >= gap for d in y[2:]):
            delta = int(gap > 1)
        assert deferred == original + delta
        assert first == 2 * a + tail + len(depths) - 1
        assert original == a + 2 * b + tail + len(depths) - 2
        assert optimum == a + b + tail + len(depths) - 2 + min(2, sum(rest) - len(rest))
    if label:
        print(label, len(queries), direct, optimum, *stats,
              "mixed numerator", first + 2 * deferred,
              "last", last_answer(rows, queries, expected))


def exhaustive(target):
    count = 0
    for keys in ((), (0,), (2, 0, 1), (0, 1, 0, None)):
        rows = tuple((k, i) for i, k in enumerate(keys))
        alphabet = tuple(dict.fromkeys(keys + (-1,)))
        for length in range(6):
            for queries in product(alphabet, repeat=length):
                for cap in range(len(keys) + 1):
                    test(target, rows, queries, cap)
                    count += 1
    print(count, "small histories with caps passed")


class Near:
    """A stable, reflexive, hash-consistent, nontransitive comparison."""

    def __init__(self, x):
        self.x = x

    def __hash__(self):
        return 0

    def __eq__(self, other):
        return abs(self.x - other.x) <= 1


def caveat(target):
    rows = (Near(0), Near(1))
    queries = (Near(4), Near(4), Near(2))
    engine = target(rows, lambda r: r, 2)
    got = tuple(engine.find(q) for q in queries)
    expected = tuple(next((i for i, r in enumerate(rows) if r == q), -1) for q in queries)
    assert expected == (-1, -1, 1) and got == (-1, -1, -1)
    print("nontransitive comparison, direct and indexed", expected, got)


def main():
    target = Prefix
    if len(sys.argv) > 1:
        spec = spec_from_file_location("reviewed", sys.argv[1])
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        target = module.TwoTouch
    exhaustive(target)
    caveat(target)
    # Shipping offers are in increasing price order, with three offers per zone.
    rows = tuple((i % 128, i) for i in range(384))
    for name, queries, cap in (
        ("zones", tuple(32 + (37 * i) % 96 for i in range(96)), 384),
        ("outlier", (-1,) + (0,) * 63, 384),
        ("two misses", (-1, -2), 384),
        ("tail", (127,) * 128, 8),
        ("head", (0,) * 3, 384),
    ):
        test(target, rows, queries, cap, name)


if __name__ == "__main__":
    main()
