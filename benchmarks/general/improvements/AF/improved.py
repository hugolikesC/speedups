"""Factor offline optimization problems and combine local changes in value."""

from bisect import bisect_left, bisect_right
from itertools import pairwise, repeat
from operator import itemgetter, sub


_OPEN = 1 << 64


def _read(ends, values, queries):
    # One entry per inclusive right endpoint, plus an unbounded last value.
    if len(values) == 1:
        return (values[0],) * len(queries)
    return tuple(map(values.__getitem__, map(bisect_left, repeat(ends), queries)))


def _add_curves(parts, solve, keys, queries):
    """Add independent piecewise constant costs, stopping at the first outage."""
    if len(parts) == 1:
        ends, values = solve(*parts[0])
        return _read(ends, values, queries)

    changes = {}
    outage = _OPEN
    total = 0
    # The right boundary is also the first cell of the following piece.
    # Process it first, then reuse that cell for the empty suffix.
    for left, right in reversed(parts):
        ends, values = solve(left, right)
        previous = values[0]
        if previous is None:
            return (None,) * len(queries)
        total += previous
        for i, end in enumerate(ends):
            value = values[i + 1]
            if value is None:
                if end < outage:
                    outage = end
                break
            if value != previous and end < outage:
                changes[end] = changes.get(end, 0) + value - previous
            previous = value

    ends = []
    values = [total]
    for end in sorted(changes):
        if end >= outage:
            break
        ends.append(end)
        total += changes[end]
        values.append(total)
    if outage < keys[-1]:
        ends.append(outage)
        values.append(None)
    return _read(ends, values, queries)


def _route(graph, queries):
    n = len(graph)
    if n == 1:
        return (0,) * len(queries)
    keys = sorted(queries)
    least = keys[0]
    parts = []
    left = far = 0
    for i in range(n - 1):
        for dest, capacity, _ in graph[i]:
            if capacity >= least and dest > far:
                far = dest
        if far <= i:
            return (None,) * len(queries)
        if far == i + 1:
            # No usable edge can jump over this vertex.
            parts.append((left, far))
            left = far

    costs = [None] * n
    valid = [-1] * n

    def solve(left, right):
        if right == left + 1:
            # Every usable edge here goes directly to the next cut.
            # Keep the cheapest offer in each requested capacity class.
            offers = {}
            for _, capacity, fee in graph[left]:
                if capacity >= least:
                    ceiling = keys[bisect_right(keys, capacity) - 1]
                    if ceiling not in offers or fee < offers[ceiling]:
                        offers[ceiling] = fee
            ends, values = [], []
            previous = None
            for ceiling in sorted(offers, reverse=True):
                price = offers[ceiling]
                if previous is None or price < previous:
                    if ceiling < keys[-1]:
                        ends.append(ceiling)
                        values.append(previous)
                    previous = price
            values.append(previous)
            ends.reverse()
            values.reverse()
            return ends, values

        costs[right] = 0
        valid[right] = _OPEN
        ends, values = [], []
        vertices = range(right - 1, left - 1, -1)
        pos = 0
        while True:
            load = keys[pos]
            for i in vertices:
                if valid[i] >= load:
                    continue
                best = None
                through = _OPEN
                for dest, capacity, fee in graph[i]:
                    if capacity < load or costs[dest] is None:
                        continue
                    price = fee + costs[dest]
                    if best is not None and price > best:
                        continue
                    limit = valid[dest]
                    if capacity < limit:
                        limit = capacity
                    if price != best or limit > through:
                        best, through = price, limit
                costs[i] = best
                valid[i] = through
            values.append(costs[left])
            bound = valid[left]
            if bound >= keys[-1]:
                return ends, values
            pos = bisect_right(keys, bound, pos + 1)
            # No request can distinguish two updates in the same gap.
            ends.append(keys[pos - 1])

    return _add_curves(parts, solve, keys, queries)


def _schedule(data, queries):
    if not data:
        return (0,) * len(queries)
    jobs = sorted(data)
    starts = list(map(itemgetter(0), jobs))
    keys = sorted(queries)
    tightest = keys[-1]
    parts = []
    left = 0
    finish = jobs[0][1]
    for i, (start, end, _) in enumerate(jobs):
        if start - finish >= tightest:
            parts.append((left, i))
            left = i
        if end > finish:
            finish = end
    parts.append((left, len(jobs)))

    # (pay, first start, minimum gap). The empty suffix has unlimited room.
    states = [(0, 0, -1)] * (len(jobs) + 1)
    empty = (0, 2 * _OPEN, _OPEN)

    def solve(left, right):
        if right - left == 1:
            return [], [jobs[left][2]]
        if right - left == 2:
            _, end, a = jobs[left]
            start, _, b = jobs[left + 1]
            gap = start - end
            if gap < keys[0]:
                return [], [max(a, b)]
            # A pair with gap >= tightest was split into singletons.
            return [keys[bisect_right(keys, gap) - 1]], [a + b, max(a, b)]

        states[right] = empty
        ends, values = [], []
        indices = range(right - 1, left - 1, -1)
        pos = 0
        while True:
            gap = keys[pos]
            best = empty
            for i in indices:
                old = states[i]
                if old[2] >= gap:
                    best = old
                    continue
                start, end, pay = jobs[i]
                nxt = bisect_left(starts, end + gap, i + 1, right)
                future, first, room = states[nxt]
                score = pay + future
                if score >= best[0]:
                    separation = first - end
                    if separation < room:
                        room = separation
                    if score > best[0] or room > best[2]:
                        best = score, start, room
                states[i] = best
            values.append(best[0])
            bound = best[2]
            if bound >= tightest:
                return ends, values
            pos = bisect_right(keys, bound, pos + 1)
            ends.append(keys[pos - 1])

    return _add_curves(parts, solve, keys, queries)


def _signal(samples, queries):
    n = len(samples)
    if n < 2:
        return (n,) * len(queries)

    # If every possible merge is isolated, each width removes one segment.
    ceiling = max(queries)
    widths = []
    adjacent = False
    for a, b in pairwise(samples):
        gap = abs(a - b)
        if gap > ceiling:
            adjacent = False
        elif adjacent:
            break
        else:
            widths.append(gap)
            adjacent = True
    else:
        if not widths:
            return (n,) * len(queries)
        widths.sort()
        return tuple(map(sub, repeat(n), map(bisect_right, repeat(widths), queries)))

    keys = sorted(queries)
    floor = keys[0]
    # Each record covers [left, right) below an earlier plan's widest span.
    pending = [(0, n, len(keys), 0, 0)]
    breaks = []
    while pending:
        left, right, stop, previous, boundary = pending.pop()
        limit = keys[stop - 1]
        start = left
        low = high = samples[left]
        count = 1
        total = widest = 0
        for i in range(left + 1, right):
            x = samples[i]
            if x < low:
                low = x
            elif x > high:
                high = x
            else:
                continue
            width = high - low
            if width <= limit:
                if width > widest:
                    widest = width
                continue

            if abs(x - samples[i - 1]) > limit:
                # This boundary is compulsory at every remaining tolerance.
                if widest > floor and i - start == 2:
                    breaks.append(widest)
                elif widest > floor:
                    end = bisect_left(keys, widest, 0, stop - 1)
                    pending.append((start, i, end, count, widest))
                total += count
                start = i
                count = 1
                widest = 0
            else:
                count += 1
            low = high = x

        if widest > floor and right - start == 2:
            breaks.append(widest)
        elif widest > floor:
            end = bisect_left(keys, widest, 0, stop - 1)
            pending.append((start, right, end, count, widest))
        total += count
        if not previous:
            baseline = total
        elif total > previous:
            breaks.extend([boundary] * (total - previous))

    if not breaks:
        return (baseline,) * len(queries)
    breaks.sort()
    return tuple(map(sub, repeat(baseline + len(breaks)),
                     map(bisect_right, repeat(breaks), queries)))


def improved(payload):
    kind, data, queries = payload
    if not queries:
        return ()
    if kind == "route":
        return _route(data, queries)
    if kind == "schedule":
        return _schedule(data, queries)
    if kind == "signal":
        return _signal(data, queries)
    raise ValueError(kind)
