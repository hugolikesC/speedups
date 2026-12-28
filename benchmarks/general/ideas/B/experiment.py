"""Share one intermediate across a few independent, ordered computations.

Each job is (first, stop, initial_state, advance). While key < stop,
advance(key, load(key), state) returns the next key and new job state.
All keys and stops are exact integers in [0, 2**63), jobs terminate,
and the shared load is pure on one immutable snapshot. See idea.md.
"""

_END = 1 << 63


def direct(load, jobs):
    """Run each ordinary loop to completion, in the supplied order."""
    result = []
    for key, stop, state, advance in jobs:
        while key < stop:
            key, state = advance(key, load(key), state)
        result.append(state)
    return tuple(result)


def _overlap(jobs):
    for i in range(1, len(jobs)):
        for j in range(i):
            if jobs[i][0] < jobs[j][1] and jobs[j][0] < jobs[i][1]:
                return True
    return False


def together(load, jobs, *, share=True):
    """While sharing is active, nondecreasing requests use one load per key."""
    m = len(jobs)
    if not share or not 2 <= m <= 4 or not _overlap(jobs):
        return direct(load, jobs)

    heads = [first if first < stop else _END for first, stop, _, _ in jobs]
    states = [job[2] for job in jobs]
    slots = range(m)
    while True:
        key = min(heads)
        if key == _END:
            return tuple(states)
        item = load(key)
        for i in slots:
            while heads[i] == key:
                _, stop, _, advance = jobs[i]
                nxt, states[i] = advance(key, item, states[i])
                heads[i] = nxt if nxt < stop else _END
        del item


def round_robin(load, jobs):
    """Interleave by turns without comparing keys. Also run with an LRU."""
    keys = [j[0] for j in jobs]
    states = [j[2] for j in jobs]
    while True:
        ran = False
        for i, (_, stop, _, visit) in enumerate(jobs):
            key = keys[i]
            if key < stop:
                keys[i], states[i] = visit(key, load(key), states[i])
                ran = True
        if not ran:
            return tuple(states)


# The demonstration loaders also return a work counter. The adapter below
# separates it from the application value before any consumer sees it.
def manuals():
    """Three editions skip different subtrees of a serialized parts manual."""
    import json

    records = []
    for section in range(9):
        audience = section // 3
        for node in range(5):
            span = 5 if not node else 1
            text = "Panel %d " % section + "fit the bracket " * (node + audience + 1)
            records.append(json.dumps((span, audience, text)).encode("ascii"))

    def load(key):
        raw = records[key]
        span, audience, text = json.loads(raw)
        return (span, audience, len(text.split())), len(raw)

    def edition(allowed):
        def advance(key, row, totals):
            span, audience, words = row
            if audience not in allowed:
                return key + span, totals
            sections, items, count = totals
            return key + 1, (sections + (span > 1), items + (span == 1), count + words)
        return 0, len(records), (0, 0, 0), advance

    return load, tuple(edition(x) for x in ((0, 1), (0, 2), (1, 2))), "JSON bytes"


def imagery():
    """Preview policies sample a strip of tiles more closely at high contrast."""
    tiles = tuple(bytes((k * 31 + x * (k % 7) + y * (k % 5)) % 256
                        for y in range(16) for x in range(16)) for k in range(48))

    def load(key):
        tile = tiles[key]
        low, high, total = 255, 0, 0
        for x in tile:
            if x < low:
                low = x
            if x > high:
                high = x
            total += x
        return (low, high, total), len(tile)

    def preview(start, threshold, stride):
        def advance(key, tile, stats):
            low, high, total = tile
            steps, brightness, contrast = stats
            gap = high - low
            jump = stride if gap < threshold else 1
            return key + jump, (steps + 1, brightness + total, max(contrast, gap))
        return start, len(tiles), (0, 0, 0), advance

    return load, (preview(0, 70, 2), preview(4, 120, 3), preview(9, 45, 2)), "pixels"


def routes():
    """Select a dispatch site under three different sets of destination weights."""
    from heapq import heappop, heappush

    n = 27
    roads = tuple(tuple(((i + d) % n, 1 + ((17 * i + 3 * d) % 19))
                        for d in (1, 4, 11)) for i in range(n))

    def load(origin):
        distance = [10**9] * n
        distance[origin] = 0
        queue = [(0, origin)]
        edges = 0
        while queue:
            cost, node = heappop(queue)
            if cost != distance[node]:
                continue
            for other, length in roads[node]:
                edges += 1
                candidate = cost + length
                if candidate < distance[other]:
                    distance[other] = candidate
                    heappush(queue, (candidate, other))
        return tuple(distance), edges

    def district(first, stop, phase):
        weights = tuple(1 + (phase * i + 7) % 13 for i in range(n))

        def advance(origin, distances, best):
            cost = sum(w * d for w, d in zip(weights, distances))
            return origin + 1, min(best, (cost, origin))
        return first, stop, (10**9, -1), advance

    jobs = (district(0, 14, 2), district(5, 23, 5), district(11, 27, 9))
    return load, jobs, "edge visits"


def _arithmetic():
    """A minimal negative control. Each independent lookup is almost free."""
    def load(key):
        return key + 1, 1
    return load


def _stride(first, stop, increment):
    def advance(key, value, total):
        return key + increment, total + value
    return first, stop, 0, advance


def cases():
    yield "manual", manuals()
    yield "preview", imagery()
    graph, jobs, unit = routes()
    yield "dispatch", (graph, jobs, unit)
    # Three requests total, all for one source. No history or training.
    yield "one source", (graph, tuple((7, 8, seed, visit) for _, _, seed, visit in jobs), unit)

    cheap = _arithmetic()
    yield "disjoint", (cheap, tuple(_stride(i, i + 8, 1) for i in (0, 8, 16)), "adds")
    yield "interlaced", (cheap, tuple(_stride(i, 36, 3) for i in range(3)), "adds")

    def reverse(key, value, total):
        return (key - 1 if key else 16), total + value
    yield "opposite", (cheap, (_stride(0, 16, 1), (15, 16, 0, reverse)), "adds")


_METHODS = ("direct", "lru1", "lru8", "round8", "full", "together")


def _gate_counts(jobs):
    """Reconstruct the short-circuit key comparisons, outside the algorithm."""
    if not 2 <= len(jobs) <= 4:
        return False, 0
    count = 0
    for i in range(1, len(jobs)):
        for j in range(i):
            count += 1
            if jobs[i][0] < jobs[j][1]:
                count += 1
                if jobs[j][0] < jobs[i][1]:
                    return True, count
    return False, count


def evaluate(loader, jobs, method):
    """Audit a cold execution. Traces are test data, never a scheduling input."""
    from functools import lru_cache

    calls = units = 0
    paths = [[] for _ in jobs]

    def load(key):
        nonlocal calls, units
        data, visits = loader(key)
        calls += 1
        units += visits
        return data

    def track(i, visit):
        def wrapped(key, item, state):
            paths[i].append(key)
            return visit(key, item, state)
        return wrapped

    plans = tuple((a, b, seed, track(i, fn)) for i, (a, b, seed, fn) in enumerate(jobs))
    m = len(jobs)
    probes = evicted = peak = gate = 0
    shared = False
    if method == "together":
        answer = together(load, plans)
        shared, gate = _gate_counts(plans)
        peak = int(shared and calls > 0)
    elif method == "direct":
        answer = direct(load, plans)
    elif method in ("lru1", "lru8", "round8", "full"):
        limit = {"lru1": 1, "lru8": 8, "round8": 8, "full": None}[method]
        cached = lru_cache(maxsize=limit)(load)
        driver = round_robin if method == "round8" else direct
        answer = driver(cached, plans)
        info = cached.cache_info()
        probes = info.hits + info.misses
        peak = info.currsize
        evicted = info.misses - peak
        cached.cache_clear()
    else:
        raise ValueError(method)

    requests = sum(map(len, paths))
    # Count key comparisons in the two loops and the interval test.
    # Dictionary internals in the controls are reported as probes instead.
    comparisons = requests + m + gate
    if shared:
        comparisons += 2 * m * calls + requests + m
    elif method == "round8":
        comparisons = m * (1 + max(map(len, paths), default=0))
    counts = (calls, units, gate, comparisons, probes, evicted, peak)
    return answer, paths, counts


def main():
    for name, (loader, jobs, unit) in cases():
        results = [evaluate(loader, jobs, method) for method in _METHODS]
        expected, paths, _ = results[0]
        if any(a != expected or p != paths for a, p, _ in results):
            raise AssertionError((name, "result or per-job request order changed"))
        requests = sum(map(len, paths))
        print(f"{name} | {len(jobs)} jobs | {requests} requests | {unit} | outputs {expected}")
        print("method      loads    work   gate   key_tests  probes  evicted reuse_slots")
        for method, (_, _, stats) in zip(_METHODS, results):
            print(f"{method:10s}", *(f"{v:7d}" for v in stats))


if __name__ == "__main__":
    main()
