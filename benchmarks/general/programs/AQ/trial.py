"""Online reuse of results certified over integer parameter intervals."""

from bisect import bisect_right
from functools import partial
from itertools import accumulate
from random import Random


_MAX = (1 << 256) - 1


def label():
    return ("Paragraph reflow during a viewport resize",
            "Delivery routes under progressively tighter road limits",
            "Sensor log compression at varying noise thresholds",
            "Revision counts at scattered historical timestamps")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # Token advances and viewport widths in 1/64 pixel units.
    tokens = tuple(64 * (18 + draw(66)) + draw(64) for _ in range(96))
    start = 64 * (430 + draw(96))
    widths = tuple(start + 4 * i + draw(5) for i in range(144))

    # Consecutive stops have a low-cost road. Longer connections vary.
    network = []
    for v in range(36):
        row = tuple((v + d, 320 + draw(1040)) for d in (4, 3, 2) if v + d < 36)
        if v < 35:
            row += ((v + 1, 50 + draw(260)),)
        network.append(row)
    limits = tuple(1290 - 5 * i - draw(5) for i in range(112))

    # Reprocess a sampled trace as the operator changes a deadband.
    samples = []
    value = draw(2000)
    for i in range(96):
        value += (draw(3001) - 1500) if i % 9 == 0 else (draw(121) - 60)
        samples.append(value)
    start = 170 + draw(110)
    tolerances = tuple(start + i + draw(9) for i in range(144))

    # Random-access lookups in a dense revision log.
    stamps = tuple(accumulate(2 + draw(15) for _ in range(256)))
    queries = tuple(draw(stamps[-1] + 15) for _ in range(224))
    return {"first": ("wrap", tokens, widths),
            "second": ("route", tuple(network), limits),
            "third": ("sensor", tuple(samples), tolerances),
            "adverse": ("asof", stamps, queries)}


def _scan(tokens, width):
    ends = []
    used = 0
    for i, advance in enumerate(tokens):
        if used and used + advance > width:
            ends.append(i)
            used = 0
        used += advance
    if tokens:
        ends.append(len(tokens))
    return tuple(ends)


def _layout(prefix, width):
    ends = []
    i, n = 0, len(prefix) - 1
    while i < n:
        # One token always fits by convention, even when oversize.
        i = bisect_right(prefix, prefix[i] + width, i + 2) - 1
        ends.append(i)
    return tuple(ends)


def _layout_band(prefix, width):
    result = _layout(prefix, width)
    low, high, start = 0, _MAX, 0
    for end in result:
        if end > start + 1:
            low = max(low, prefix[end] - prefix[start])
        if end + 1 < len(prefix):
            high = min(high, prefix[end + 1] - prefix[start] - 1)
        start = end
    return low, high, result


def _path(graph, limit):
    goal = len(graph) - 1
    if not goal:
        return (0,)
    parent = [-1] * len(graph)
    parent[0] = 0
    queue = [0]
    for v in queue:
        for u, fee in graph[v]:
            if fee <= limit and parent[u] == -1:
                parent[u] = v
                if u == goal:
                    path = [u]
                    while u:
                        u = parent[u]
                        path.append(u)
                    return tuple(reversed(path))
                queue.append(u)
    return ()


def _path_band(graph, limit):
    path = _path(graph, limit)
    low = 0
    for v, u in zip(path, path[1:]):
        for dest, fee in graph[v]:
            if dest == u and fee <= limit:
                low = max(low, fee)
                break
    # Tightening cannot introduce a better path or an earlier tie.
    return low, limit, path


def _sample(values, threshold):
    if not values:
        return ()
    kept = [0]
    low, high = values[0] - threshold, values[0] + threshold
    for i, value in enumerate(values):
        if value < low or value > high:
            kept.append(i)
            low, high = value - threshold, value + threshold
    return tuple(kept)


def _sample_band(values, threshold):
    if not values:
        return 0, _MAX, ()
    kept = [0]
    low, high, last = 0, _MAX, values[0]
    for i, value in enumerate(values):
        distance = abs(value - last)
        if distance > threshold:
            high = min(high, distance - 1)
            kept.append(i)
            last = value
        elif distance > low:
            low = distance
    return low, high, tuple(kept)


def _count_band(stamps, time):
    i = bisect_right(stamps, time)
    low = stamps[i - 1] if i else 0
    high = stamps[i] - 1 if i < len(stamps) else _MAX
    return low, high, i


def direct(payload):
    op, data, queries = payload
    if op == "asof":
        return tuple(bisect_right(data, x) for x in queries)
    solve = {"wrap": _scan, "route": _path, "sensor": _sample}[op]
    return tuple(solve(data, x) for x in queries)


def strong(payload):
    op, data, queries = payload
    if op == "asof":
        return tuple(map(partial(bisect_right, data), queries))
    if op == "wrap":
        data = tuple(accumulate(data, initial=0))
        solve = _layout
    elif op == "route":
        # Two limits between the same edge fees enable identical graphs.
        fees = sorted({fee for row in data for _, fee in row})
        solve = _path
    else:
        solve = _sample

    memo = {}
    out = []
    for x in queries:
        key = bisect_right(fees, x) if op == "route" else x
        value = memo.get(key)
        if value is None:
            value = memo[key] = solve(data, x)
        out.append(value)
    return tuple(out)


def _reuse(data, queries, solve, certify):
    # Protect the last hit. Try a second interval learned on a miss.
    low, high, value = 1, 0, None
    a, b, trial = 1, 0, None
    misses = pause = 0
    out = []
    for x in queries:
        if low <= x <= high:
            out.append(value)
            misses = pause = 0
        elif a <= x <= b:
            low, a = a, low
            high, b = b, high
            value, trial = trial, value
            out.append(value)
            misses = pause = 0
        elif pause:
            pause -= 1
            out.append(solve(data, x))
        else:
            a, b, trial = certify(data, x)
            out.append(trial)
            misses += 1
            if misses == 4:
                misses, pause = 0, 28
    return tuple(out)


def optimized(payload):
    op, data, queries = payload
    if op == "wrap":
        data = tuple(accumulate(data, initial=0))
        solve, certify = _layout, _layout_band
    elif op == "route":
        solve, certify = _path, _path_band
    elif op == "sensor":
        solve, certify = _sample, _sample_band
    else:
        solve, certify = bisect_right, _count_band
    return _reuse(data, queries, solve, certify)
