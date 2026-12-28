"""Batch interval totals over immutable sources, using job-local state."""

from operator import mul


def _scattered(sources, queries):
    # Sparse prefix sums at requested endpoints only. Coverage lets us
    # skip gaps without losing the difference across any queried range.
    events = [{} for _ in sources]
    for k, a, b in queries:
        edges = events[k]
        edges[a] = edges.get(a, 0) + 1
        edges[b] = edges.get(b, 0) - 1

    for data, edges in zip(sources, events):
        active = previous = total = 0
        for end in sorted(edges):
            if active:
                part = data[previous:end]
                total += sum(map(mul, part, part))
            active += edges[end]
            edges[end] = total
            previous = end
    return tuple(events[k][b] - events[k][a] for k, a, b in queries)


def _energy(sources, queries):
    # Preview query geometry only. Never scan the samples twice to select a plan.
    if len(queries) >= 24:
        prior = {}
        local = 0
        for k, a, b in queries[:16]:
            if k in prior:
                x, y = prior[k]
                if abs(a - x) + abs(b - y) < b - a:
                    local += 1
            prior[k] = a, b
        if local < 3:
            return _scattered(sources, queries)

    last = [(0, -1, 0)] * len(sources)
    out = []
    for k, a, b in queries:
        data = sources[k]
        x, y, total = last[k]
        if x <= a < y <= b and a - x <= y - a:
            for sample in data[x:a]:
                total -= sample * sample
            for sample in data[y:b]:
                total += sample * sample
        elif a <= x < b <= y and y - b <= b - x:
            for sample in data[b:y]:
                total -= sample * sample
            for sample in data[a:x]:
                total += sample * sample
        else:
            part = data[a:b]
            total = sum(map(mul, part, part))
        last[k] = a, b, total
        out.append(total)
    return tuple(out)


def _sales(sources, queries):
    # A growing report has a stable start and can resume at its cursor.
    cursors = [(0, 0, 0)] * len(sources)
    out = []
    for k, a, b in queries:
        start, stop, total = cursors[k]
        if start != a or b < stop:
            stop, total = a, 0
        for units, cents, credit in sources[k][stop:b]:
            total += units * cents - credit
        cursors[k] = a, b, total
        out.append(total)
    return tuple(out)


def _breaks(sources, queries):
    count = [data.count for data in sources]
    last = [(0, -1, 0)] * len(sources)
    out = []
    for k, a, b in queries:
        x, y, total = last[k]
        scan = count[k]
        if x <= a < y <= b and a - x <= y - a:
            total += scan(b"\n", y, b) - scan(b"\n", x, a)
        elif a <= x < b <= y and y - b <= b - x:
            total += scan(b"\n", a, x) - scan(b"\n", b, y)
        else:
            total = scan(b"\n", a, b)
        last[k] = a, b, total
        out.append(total)
    return tuple(out)


def competitor(payload):
    kind, sources, queries = payload
    if kind == "energy":
        return _energy(sources, queries)
    if kind == "sales":
        return _sales(sources, queries)
    if kind == "breaks":
        return _breaks(sources, queries)
    raise ValueError(kind)
