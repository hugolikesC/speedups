"""Online reuse of exact scalar decision intervals across three applications."""

from bisect import bisect_right
from itertools import accumulate
from random import Random


def label():
    return ("Wrap interface controls under changing viewport widths",
            "Admit priority jobs under changing time budgets",
            "Find minimum hops under per-link transit limits",
            "Admit priority jobs under widely scattered budgets")


def _wrap(widths, limit):
    ends = []
    used = 0
    for i, width in enumerate(widths):
        size = used + width
        if used and limit < size:
            ends.append(i)
            used = width
        else:
            used = size
    if widths:
        ends.append(len(widths))
    return tuple(ends)


def _jobs(costs, limit):
    chosen = []
    spent = 0
    for i, cost in enumerate(costs):
        total = spent + cost
        if limit < total:
            continue
        chosen.append(i)
        spent = total
    return tuple(chosen)


def _hops(graph, limit):
    dist = [-1] * len(graph)
    dist[0] = 0
    queue = [0]
    for u in queue:
        depth = dist[u] + 1
        for v, delay in graph[u]:
            if dist[v] < 0 and not limit < delay:
                dist[v] = depth
                queue.append(v)
    return tuple(dist)


def _solver(kind):
    if kind == "wrap":
        return _wrap
    if kind == "jobs":
        return _jobs
    if kind == "hops":
        return _hops
    raise ValueError(kind)


def direct(payload):
    kind, data, requests = payload
    solve = _solver(kind)
    return tuple(solve(data, q) for q in requests)


def _compile(kind, data):
    if kind == "wrap":
        # Prefix sums jump directly to the end of the next row.
        sums = (0, *accumulate(data))
        n = len(data)

        def lines(width):
            ends = []
            i = 0
            while i < n:
                i = bisect_right(sums, sums[i] + width, i + 2) - 1
                ends.append(i)
            return tuple(ends)

        return lines, None

    if kind == "jobs":
        # On a rejection, skip everything up to the next smaller duration.
        n = len(data)
        sums = tuple(accumulate(data))
        smaller = [n] * n
        for i in range(n - 2, -1, -1):
            j = i + 1
            while j < n and data[j] >= data[i]:
                j = smaller[j]
            smaller[i] = j

        def admit(budget):
            i = bisect_right(sums, budget)
            result = list(range(i))
            if i:
                budget -= sums[i - 1]
            if i < n:
                i = smaller[i]
            while i < n:
                cost = data[i]
                if cost <= budget:
                    result.append(i)
                    budget -= cost
                    i += 1
                else:
                    i = smaller[i]
            return tuple(result)

        return admit, None

    # Equal ranks enable exactly the same links, regardless of query order.
    cuts = sorted({delay for row in data for _, delay in row})
    return lambda q: _hops(data, q), cuts


def _indexed(kind, data, requests, out):
    solve, cuts = _compile(kind, data)
    cache = {}
    for q in requests:
        key = q if cuts is None else bisect_right(cuts, q)
        result = cache.get(key)
        if result is None:
            result = cache[key] = solve(q)
        out.append(result)


def strong(payload):
    kind, data, requests = payload
    out = []
    _indexed(kind, data, requests, out)
    return tuple(out)


class _Probe:
    """Witness all integer limits with this exact comparison trace."""

    __slots__ = ("value", "low", "high")

    def __init__(self, value):
        self.value = value
        self.low = 0
        self.high = 1 << 256

    def __lt__(self, cut):
        if self.value < cut:
            if cut < self.high:
                self.high = cut
            return True
        if cut > self.low:
            self.low = cut
        return False


def optimized(payload):
    kind, data, requests = payload
    solve = _solver(kind)
    starts, entries, out = [], [], []
    stream = iter(requests)
    streak = 0
    for q in stream:
        pos = bisect_right(starts, q)
        if pos:
            high, answer = entries[pos - 1]
            if q < high:
                out.append(answer)
                streak = 0
                continue
        probe = _Probe(q)
        answer = solve(data, probe)
        out.append(answer)
        streak += 1
        if streak == 12 or len(entries) == 64:
            _indexed(kind, data, stream, out)
            break
        starts.insert(pos, probe.low)
        entries.insert(pos, (probe.high, answer))
    return tuple(out)


def cases(seed):
    draw = Random(seed).random

    def below(n):
        return int(draw() * n)

    def requests(centers, radius, count):
        # Interleaved clients, small measurement jitter and some exact retries.
        values = []
        for _ in range(count):
            if values and below(5) == 0:
                values.append(values[-1])
            else:
                base = centers[below(len(centers))]
                values.append(base + below(2 * radius + 1) - radius)
        return tuple(values)

    widths = tuple(12 * 64 + below(62 * 64) for _ in range(52))
    viewports = tuple((170 + i * 62 + below(28)) * 64 for i in range(6))
    first = ("wrap", widths, requests(viewports, 64, 256))

    costs = tuple(200 + below(4000) for _ in range(48))
    budgets = tuple(5500 + 7200 * i + below(1800) for i in range(6))
    second = ("jobs", costs, requests(budgets, 100, 256))

    graph = []
    for u in range(22):
        choices = [v for v in range(22) if u != v]
        graph.append(tuple((choices.pop(below(len(choices))), 1 + below(1000))
                           for _ in range(8)))
    limits = tuple(420 + i * 145 + below(40) for i in range(4))
    third = ("hops", tuple(graph), requests(limits, 55, 128))

    other = tuple(500 + below(20000) for _ in range(32))
    total = sum(other)
    adverse = ("jobs", other, tuple(below(total) for _ in range(224)))
    return {"first": first, "second": second, "third": third, "adverse": adverse}
