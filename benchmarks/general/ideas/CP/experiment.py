"""Ordered equality selection over a fixed tuple, with optional result limits."""

from collections import defaultdict
from itertools import islice


def identity(row):
    return row


def direct(rows, key=identity):
    """Scan from the start on every call."""
    def select(value, limit=None):
        if limit == 0:
            return ()
        out = []
        for row in rows:
            if key(row) == value:
                out.append(row)
                if limit is not None and len(out) == limit:
                    break
        return tuple(out)

    return select


def _take(group, limit):
    if limit is not None and limit < len(group):
        return tuple(islice(group, limit))
    return tuple(group)


def eager(rows, key=identity):
    """Build every group before the first call."""
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)

    def select(value, limit=None):
        if limit == 0:
            return ()
        return _take(groups.get(value, ()), limit)

    return select


class Adaptive:
    """Promote only the part of the ordered scan reached a second time."""

    def __init__(self, rows, key=identity):
        self.rows = rows
        self.key = key
        self.groups = defaultdict(list)
        self.built = self.seen = 0

    def __call__(self, value, limit=None):
        if limit == 0:
            return ()
        rows, key, groups = self.rows, self.key, self.groups
        b, h = self.built, self.seen
        if b:
            head = groups.get(value, ())
            if b == len(rows) or (limit is not None and len(head) >= limit):
                return _take(head, limit)
            out = list(head)
        else:
            out = []

        # Previously scanned once. Append in original order as we search.
        for i in range(b, h):
            row = rows[i]
            label = key(row)
            groups[label].append(row)
            if label == value:
                out.append(row)
                if limit is not None and len(out) == limit:
                    self.built = i + 1
                    return tuple(out)
        self.built = h

        # First visits perform no dictionary work.
        for i in range(h, len(rows)):
            row = rows[i]
            if key(row) == value:
                out.append(row)
                if limit is not None and len(out) == limit:
                    self.seen = i + 1
                    return tuple(out)
        self.seen = len(rows)
        return tuple(out)


def examples():
    # First definition wins across configuration layers, with one cold miss.
    config = tuple((i % 512, i // 512) for i in range(2048))
    yield "configuration", config, lambda row: row[0], [(-1, 1)] + [
        (i % 64, 1) for i in range(128)
    ]

    # Join invoices to their interleaved line items, preserving line order.
    lines = tuple(((37 * i) % 128, i, i % 17 + 1) for i in range(2048))
    yield "invoices", lines, lambda row: row[0], [(i, None) for i in range(96)]

    # First three citations for each normalized term in a text concordance.
    tokens = tuple((i, "Term" + str(i % 128)) for i in range(2048))
    yield "concordance", tokens, lambda row: row[1].lower(), [
        ("term" + str(i), 3) for i in range(128)
    ]

    distinct = tuple(range(2048))
    yield "one miss", distinct, identity, [(-1, 1)]
    yield "two misses", distinct, identity, [(-1, 1), (-2, 1)]
    yield "first row", distinct, identity, [(0, 1)] * 128
    yield "dense output", (1,) * 2048, identity, [(1, None)] * 32


def demonstrate(name, rows, key, requests):
    # The projection counter is confined to the demonstration.
    calls = 0

    def counted(row):
        nonlocal calls
        calls += 1
        return key(row)

    scan = direct(rows, counted)
    online = Adaptive(rows, counted)
    full = eager(rows, counted)
    setup = calls
    assert setup == len(rows)
    linear = visits = probes = emitted = 0
    largest = second = 0
    for value, limit in requests:
        before = calls
        expected = scan(value, limit)
        depth = calls - before
        linear += depth
        largest, second = sorted((largest, second, depth), reverse=True)[:2]
        probes += int(bool(online.built) and limit != 0)
        before = calls
        actual = online(value, limit)
        visits += calls - before
        indexed = full(value, limit)
        assert expected == actual == indexed
        assert (online.seen, online.built) == (largest, second)
        assert visits == largest + second
        emitted += len(actual)
    assert calls == setup + linear + visits
    posts = sum(map(len, online.groups.values()))
    assert posts == second
    print(f"{name:14} {len(requests):3} {linear:7} {setup:5} {visits:6} "
          f"{probes:5} {posts:5} {len(online.groups):5} {emitted:6}")


if __name__ == "__main__":
    print("case             Q  direct eager online probe posts  keys output")
    for sample in examples():
        demonstrate(*sample)
