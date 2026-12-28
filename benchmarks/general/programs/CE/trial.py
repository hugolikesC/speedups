"""Ordered successor lookups for graph discovery, picking and transcript search."""

from bisect import bisect_left
from collections import defaultdict, deque
from random import Random


def _scan(rows, key, start):
    for i in range(start, len(rows)):
        if rows[i][0] == key:
            return i
    return -1


class _Prefix:
    """Each direct row visit pays for at most one later index entry."""

    def __init__(self, rows):
        self.rows = rows
        self.positions = defaultdict(list)
        self.ready = self.funded = 0

    def find(self, key, start):
        rows = self.rows
        if start >= len(rows):
            return -1
        positions = self.positions
        if start < self.ready:
            hits = positions.get(key)
            if hits and hits[-1] >= start:
                if hits[0] >= start:
                    return hits[0]
                return hits[bisect_left(hits, start)]

        # Only a search overlapping the funded prefix can trigger a build.
        if start < self.funded:
            for i in range(self.ready, self.funded):
                item = rows[i][0]
                positions[item].append(i)
                if i >= start and item == key:
                    self.ready = i + 1
                    return i
            self.ready = start = self.funded

        # A distant seek earns credit for actual visits, never the skipped gap.
        result = _scan(rows, key, start)
        stop = len(rows) if result < 0 else result + 1
        self.funded += stop - start
        return result


def _job(payload, find):
    kind, rows, queries = payload
    out = []
    if kind == "dependencies":
        pending = deque(queries)
        visited = set()
        while pending:
            name = pending.popleft()
            if name not in visited:
                visited.add(name)
                i = find(name, 0)
                out.append((name, i))
                if i >= 0:
                    pending.extend(rows[i][1])

    elif kind == "picking":
        # Consume partial lots across orders without ever reusing a unit.
        cursor = {}
        n = len(rows)
        for sku, demand in queries:
            i, left = cursor.get(sku, (-1, 0))
            picks = []
            while demand and i < n:
                if not left:
                    i = find(sku, i + 1)
                    if i < 0:
                        i = n
                        break
                    left = rows[i][1]
                units = min(left, demand)
                picks.append((i, units))
                left -= units
                demand -= units
            cursor[sku] = i, left
            out.append((tuple(picks), demand))

    elif kind == "transcript":
        for start, words in queries:
            times = []
            for word in words:
                i = find(word, start)
                if i < 0:
                    times.clear()
                    break
                times.append(rows[i][1])
                start = i + 1
            out.append(tuple(times))
    else:
        raise ValueError("unknown job")
    return tuple(out)


def direct(payload):
    rows = payload[1]
    return _job(payload, lambda key, start: _scan(rows, key, start))


def strong(payload):
    kind, rows, _ = payload
    if kind == "dependencies":
        # The first declaration shadows later versions.
        first = {}
        for i, row in enumerate(rows):
            first.setdefault(row[0], i)
        return _job(payload, lambda key, start: first.get(key, -1))

    places = defaultdict(list)
    if kind == "picking":
        # Only forward consumption is needed here. Pop from the cheap end.
        for i in range(len(rows) - 1, -1, -1):
            places[rows[i][0]].append(i)

        def take(key, start):
            stack = places.get(key)
            return stack.pop() if stack else -1

        return _job(payload, take)

    for i, row in enumerate(rows):
        places[row[0]].append(i)

    def successor(key, start):
        hits = places.get(key, ())
        j = bisect_left(hits, start)
        return hits[j] if j < len(hits) else -1

    return _job(payload, successor)


def optimized(payload):
    return _job(payload, _Prefix(payload[1]).find)


def label():
    return (
        "Resolve package dependencies across priority-ordered catalogs",
        "Fill warehouse orders from lots in expiry order",
        "Locate ordered word sequences in a timestamped transcript",
        "Handle two out-of-stock items before ordinary warehouse orders",
    )


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # A project overlay precedes a large shared package catalog.
    size = 4096 + draw(384)
    local = 70 + draw(16)
    overlay = []
    for i in range(local):
        children = [f"pkg{j}" for j in (2 * i + 1, 2 * i + 2) if j < local]
        if i and draw(3) == 0:
            children.append(f"pkg{draw(i)}")
        overlay.append((f"pkg{i}", tuple(children)))
    overlay.sort(key=lambda row: rng.random())
    catalog = tuple(overlay) + tuple(
        (f"pkg{i}", (f"pkg{draw(size)}",)) for i in range(size)
    )
    roots = ("pkg0", f"pkg{1 + draw(local - 1)}")

    def lots(n):
        return tuple((draw(24), 3 + draw(8)) for _ in range(n))

    def orders(n):
        return tuple((draw(24), 1 + draw(4)) for _ in range(n))

    stock = lots(4096 + draw(384))
    batch = orders(104 + draw(12))

    words = ("now", "here", "turn", "start", "move", "slow", "step", "again",
             "left", "right", "end", "stop", "next", "then", "back", "go")
    transcript = tuple((words[draw(len(words))], i * 250 + draw(75))
                       for i in range(4096 + draw(384)))
    searches = tuple((draw(40), tuple(words[draw(len(words))]
                                      for _ in range(3 + draw(3))))
                     for _ in range(62 + draw(8)))

    scarce = lots(2048 + draw(256))
    short = ((24, 1 + draw(5)), (25, 1 + draw(5))) + orders(6 + draw(5))
    return {
        "first": ("dependencies", catalog, roots),
        "second": ("picking", stock, batch),
        "third": ("transcript", transcript, searches),
        "adverse": ("picking", scarce, short),
    }
