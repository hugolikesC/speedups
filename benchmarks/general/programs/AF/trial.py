"""Exact offline batches of increasingly restrictive optimization problems."""

from bisect import bisect_right
from random import Random


# All application parameters have magnitude below 2**64.
_OPEN = 1 << 64


def _fare(graph, load):
    dist = [None] * len(graph)
    dist[0] = 0
    for i, edges in enumerate(graph):
        cost = dist[i]
        if cost is None:
            continue
        for j, limit, fee in edges:
            if limit >= load:
                alt = cost + fee
                if dist[j] is None or alt < dist[j]:
                    dist[j] = alt
    return dist[-1]


def _fare_plan(graph, load):
    dist = [None] * len(graph)
    capacity = [_OPEN] * len(graph)
    dist[0] = 0
    for i, edges in enumerate(graph):
        cost = dist[i]
        if cost is None:
            continue
        incoming = capacity[i]
        for j, limit, fee in edges:
            if limit >= load:
                alt = cost + fee
                if dist[j] is None or alt < dist[j]:
                    dist[j] = alt
                    capacity[j] = incoming if incoming < limit else limit
    return dist[-1], capacity[-1]


def _profit(data, gap):
    jobs, ends = data
    best = [0]
    for i, (end, start, pay) in enumerate(jobs):
        p = bisect_right(ends, start - gap, 0, i)
        take = best[p] + pay
        best.append(take if take > best[-1] else best[-1])
    return best[-1]


def _profit_plan(data, gap):
    jobs, ends = data
    # A prefix optimum carries its actual last finish and minimum rest time.
    plans = [(0, None, _OPEN)]
    for i, (end, start, pay) in enumerate(jobs):
        p = bisect_right(ends, start - gap, 0, i)
        value, last, rest = plans[p]
        take = value + pay
        if take > plans[-1][0]:
            if last is not None:
                if start - last < rest:
                    rest = start - last
            plans.append((take, end, rest))
        else:
            plans.append(plans[-1])
    value, _, rest = plans[-1]
    return value, rest


def _segments(samples, tightness):
    limit = -tightness
    if not samples:
        return 0
    lo = hi = samples[0]
    count = 1
    for x in samples:
        if x < lo:
            lo = x
        elif x > hi:
            hi = x
        if hi - lo > limit:
            count += 1
            lo = hi = x
    return count


def _segment_plan(samples, tightness):
    limit = -tightness
    if not samples:
        return 0, _OPEN
    lo = hi = samples[0]
    count, widest = 1, 0
    for x in samples:
        if x < lo:
            lo = x
        elif x > hi:
            hi = x
        span = hi - lo
        if span > limit:
            count += 1
            lo = hi = x
        elif span > widest:
            widest = span
    return count, -widest


def _prepare(payload):
    kind, data, queries = payload
    if kind == "route":
        return _fare, _fare_plan, data, queries
    if kind == "schedule":
        jobs = sorted((end, start, pay) for start, end, pay in data)
        return _profit, _profit_plan, (jobs, [j[0] for j in jobs]), queries
    if kind == "signal":
        return _segments, _segment_plan, data, tuple(-v for v in queries)
    raise ValueError("Unknown application")


def direct(payload):
    solve, _, data, queries = _prepare(payload)
    return tuple(solve(data, x) for x in queries)


def strong(payload):
    """Bracket constant answers by monotonicity, without inspecting a plan."""
    solve, _, data, queries = _prepare(payload)
    keys = sorted(set(queries))
    n = len(keys)
    if not n:
        return ()
    values = [None] * n
    values[0] = solve(data, keys[0])
    if n > 1:
        values[-1] = solve(data, keys[-1])
    stack = [(0, n-1)]
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        if values[i] == values[j]:
            values[i+1:j] = [values[i]] * (j-i-1)
        else:
            mid = (i+j) // 2
            values[mid] = solve(data, keys[mid])
            stack.append((i, mid))
            stack.append((mid, j))
    lookup = dict(zip(keys, values))
    return tuple(map(lookup.__getitem__, queries))


def _sweep(solve, plan, data, queries):
    # If consecutive certificates have no reuse, pause witness discovery.
    answers = {}
    through, streak, pause = None, 0, 0
    for x in sorted(set(queries)):
        if through is not None and x <= through:
            streak = 0
        elif pause:
            value = solve(data, x)
            pause -= 1
        elif streak == 6:
            value = solve(data, x)
            streak, pause = 0, 15
        else:
            value, through = plan(data, x)
            streak += 1
        answers[x] = value
    return tuple(map(answers.__getitem__, queries))


def optimized(payload):
    return _sweep(*_prepare(payload))


def label():
    return ("Least freight cost by shipment weight",
            "Maximum job revenue by required turnaround",
            "Fewest signal segments by amplitude tolerance",
            "Stepped signal with a new optimum at every tolerance")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    # Topologically numbered stations, with local and express connections.
    graph = []
    for i in range(12):
        edges = []
        for step in (1, 2, 4, 6):
            if i + step < 12:
                cap = 9500 + draw(501) if step == 1 else 700 + draw(8800)
                edges.append((i + step, cap, 10 + 4*step + draw(13)))
        graph.append(tuple(edges))
    weights = tuple(1 + draw(10000) for _ in range(192))

    jobs = []
    for _ in range(24):
        start = draw(20000)
        jobs.append((start, start + 250 + draw(1800), 10 + draw(110)))
    turns = tuple(draw(6000) for _ in range(192))

    signal = []
    level = 3000
    for _ in range(8):
        level += draw(1601) - 800
        signal.extend(level + draw(90) for _ in range(5))
    tolerances = tuple(draw(1800) for _ in range(192))

    # Each pair can become one segment at exactly one additional setting.
    stairs, cuts = [], []
    for i in range(48):
        base = 2000*i + draw(50)
        span = 10*i + 1 + draw(9)
        stairs.extend((base, base + span))
        cuts.append(span)
    for i in range(len(cuts)-1, 0, -1):
        j = draw(i+1)
        cuts[i], cuts[j] = cuts[j], cuts[i]

    return {
        "first": ("route", tuple(graph), weights),
        "second": ("schedule", tuple(jobs), turns),
        "third": ("signal", tuple(signal), tolerances),
        "adverse": ("signal", tuple(stairs), tuple(cuts)),
    }
