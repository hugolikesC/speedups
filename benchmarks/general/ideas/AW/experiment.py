"""Route ordered rows to capped subscribers, with optional cost certificates."""

from collections import Counter
from itertools import islice


class _Group:
    def __init__(self, cap, counts):
        self.cap, self.counts = cap, counts
        self.quota, self.ids, self.next = 0, [], None

    def __lt__(self, other):
        self.counts["sort"] += 1
        return self.cap < other.cap


class Router:
    """One immutable source. Calls take a visible sequence of (cap, quota)."""

    def __init__(self, n, cost, bounds=None):
        self.n, self.cost, self.bounds = n, cost, bounds
        self.counts = Counter()
        self.rows = {}
        self.cursors = {}  # Used only by the persistent cursor comparison.

    def _resolve(self, i):
        self.counts["exact"] += 1
        value = self.cost(i)
        pair = self.rows[i] = (value, value)
        return pair

    def _read(self, i):
        self.counts["reads"] += 1
        pair = self.rows.get(i)
        if pair is None:
            if self.bounds is None:
                return self._resolve(i)
            self.counts["bound"] += 1
            pair = self.rows[i] = self.bounds(i)
        return pair

    def _test(self, i, pair, cap):
        self.counts["tests"] += 1
        lo, hi = pair
        self.counts["cmp"] += 1
        if self.bounds is None:
            return lo <= cap, pair
        if cap < lo:
            return False, pair
        self.counts["cmp"] += 1
        if cap < hi:
            pair = self._resolve(i)
            self.counts["cmp"] += 1
            return pair[0] <= cap, pair
        return True, pair

    def direct(self, requests):
        """No index. Stop each independent scan at its own quota."""
        out = []
        for cap, quota in requests:
            ids = []
            if quota:
                for i in range(self.n):
                    self.counts["exact"] += 1
                    self.counts["tests"] += 1
                    self.counts["cmp"] += 1
                    if self.cost(i) <= cap:
                        ids.append(i)
                        self.counts["append"] += 1
                        if len(ids) == quota:
                            break
            out.append(tuple(ids))
        return tuple(out)

    def scan(self, requests, resume=False):
        """Row cache alone, or additionally retain one result cursor per cap."""
        out = []
        for cap, quota in requests:
            if not quota:
                out.append(())
                continue
            i, ids = 0, []
            if resume:
                self.counts["lookup"] += 1
                i, ids = self.cursors.get(cap, (i, ids))
            while i < self.n and len(ids) < quota:
                ok, _ = self._test(i, self._read(i), cap)
                if ok:
                    self.counts["append"] += 1
                    ids.append(i)
                i += 1
            if resume:
                self.counts["save"] += 1
                self.cursors[cap] = (i, ids)
            out.append(tuple(islice(ids, min(len(ids), quota))))
        return tuple(out)

    def route(self, requests):
        if self.n <= 1 or len(requests) <= 1:
            return self.scan(requests)
        counts = self.counts
        groups, tickets = {}, []
        for cap, quota in requests:
            if quota == 0:
                tickets.append(None)
                continue
            counts["lookup"] += 1
            g = groups.get(cap)
            if g is None:
                counts["group"] += 1
                g = groups[cap] = _Group(cap, counts)
            g.quota = max(g.quota, quota)
            tickets.append(g)

        # Prepend in increasing order so the loosest live cap comes first.
        head = None
        for g in sorted(groups.values()):
            g.next, head = head, g
        for i in range(self.n):
            if head is None:
                break
            pair = self._read(i)
            previous, g = None, head
            while g is not None:
                ok, pair = self._test(i, pair, g.cap)
                if not ok:
                    break  # Every remaining live cap is stricter.
                counts["append"] += 1
                g.ids.append(i)
                if len(g.ids) == g.quota:
                    counts["unlink"] += 1
                    if previous is None:
                        head = g.next
                    else:
                        previous.next = g.next
                else:
                    previous = g
                g = g.next
        return tuple(() if g is None else tuple(islice(g.ids, min(len(g.ids), quota)))
                     for g, (_, quota) in zip(tickets, requests))


def edits(a, b):
    row = list(range(len(b) + 1))
    for i, left in enumerate(a, 1):
        new = [i]
        for j, right in enumerate(b, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (left != right)))
        row = new
    return row[-1]


def waves(caps):
    return tuple(tuple((caps[(7 * j + 5 * w) % len(caps)],
                        (j * 5 + j // len(caps) + w * 3) % 13)
                       for j in range(48)) for w in range(3))


def examples():
    # Each workload provides the cost and its bounds from the same source.
    fields = tuple(('abc"d' * 22)[:4 + (i * 23) % 100] for i in range(64))
    yield ("csv", 64, lambda i: len(fields[i]) + 2 + fields[i].count('"'),
           lambda i: (len(fields[i]) + 2, 2 * len(fields[i]) + 2),
           waves(tuple(range(6, 30))), lambda i: len(fields[i]))

    # Grid cell coordinates are part of the input, not computed from the points.
    cells = tuple((4 * ((i * 17) % 32), 4 * (i % 5)) for i in range(64))
    clouds = tuple(tuple((x + (i + 3*j) % 4, y + (i + j*j) % 4)
                         for j in range(8)) for i, (x, y) in enumerate(cells))

    def box(i):
        x, y = cells[i]
        return x*x + y*y, (x+3)**2 + (y+3)**2

    yield ("radius", 64, lambda i: min(x*x + y*y for x, y in clouds[i]),
           box, waves(tuple(r*r for r in range(5, 29))), lambda i: len(clouds[i]))

    query = "watercolor"
    words = tuple((query[:i % 11] + "x" * 32)[:1 + (i * 13) % 32]
                  for i in range(64))
    yield ("edits", 64, lambda i: edits(words[i], query),
           lambda i: (abs(len(words[i]) - len(query)), max(len(words[i]), len(query))),
           waves(tuple(range(8))), lambda i: len(words[i]) * len(query))

    # Negative controls. No decision is certified on the first probe.
    dense = tuple((1 + 17*j % 48, 1) for j in range(48))
    yield "dense", 64, lambda i: 1, lambda i: (0, 100), (dense,) * 3, lambda i: 1
    repeated = tuple((20, 1 + j % 12) for j in range(48))
    yield "repeat", 64, lambda i: 99, lambda i: (0, 100), (repeated,) * 3, lambda i: 1


def compare(name, n, cost, bounds, batches, units):
    expected = None
    methods = (("direct", "direct", False), ("memo", "scan", False),
               ("cursor", "cursor", True), ("sweep", "route", False),
               ("both", "route", True))
    for label, method, use_bounds in methods:
        def measured(i):
            nonlocal work
            work += units(i)
            return cost(i)

        work = 0
        obj = Router(n, measured, bounds if use_bounds else None)
        run = {"direct": obj.direct, "scan": obj.scan, "route": obj.route,
               "cursor": lambda q: obj.scan(q, resume=True)}[method]
        result = tuple(run(q) for q in batches)
        if expected is None:
            expected = result
        assert result == expected, (name, label)
        c = obj.counts
        c["units"] = work
        c["out"] = sum(len(ids) for batch in result for ids in batch)
        c["rows"] = len(obj.rows)
        c["caps"] = len(obj.cursors)
        c["kept"] = sum(len(ids) for _, ids in obj.cursors.values())
        keys = "out exact units bound reads tests cmp append lookup save group sort unlink rows caps kept"
        if label == "direct":
            print(name, sum(map(len, batches)), "requests")
            print("method", keys)
        print(label, *(c[key] for key in keys.split()))


if __name__ == "__main__":
    for example in examples():
        compare(*example)
