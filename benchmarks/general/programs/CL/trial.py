"""Learn the next decision boundary in a batch of integer parameter queries."""

from bisect import bisect_left, bisect_right
from itertools import accumulate
from random import Random


def label():
    return ("Wrap inline boxes for fractional preview widths",
            "Thin a map trail for a batch of zoom tolerances",
            "Replay work queue admission at candidate capacities",
            "Reflow a layout across widely separated widths")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def nearby(base, stride, radius):
        return tuple(base + stride * pick(4) + pick(2 * radius + 1) - radius
                     for _ in range(128))

    boxes = tuple(900 + pick(2500) for _ in range(96))
    widths = nearby(12800, 2048, 40)
    x = y = 0
    trail = []
    for _ in range(96):
        x += 200 + pick(350)
        y += pick(721) - 360
        trail.append((x, y))
    radii = nearby(1728, 384, 24)
    events = tuple((50000 if i % 16 == 0 else pick(1300), 900 + pick(2400))
                   for i in range(96))
    capacities = nearby(10800, 3300, 64)
    other = tuple(600 + pick(2200) for _ in range(96))
    sweep = tuple(2700 + 61 * i + pick(61) for i in range(128))
    return {"first": ("layout", boxes, widths),
            "second": ("trail", tuple(trail), tuple(r * r for r in radii)),
            "third": ("queue", events, capacities),
            "adverse": ("layout", other, sweep)}


def _layout(boxes, limit):
    ends = []
    used = 0
    for i, width in enumerate(boxes):
        new = used + width
        if limit >= new:
            used = new
        else:
            if i:
                ends.append(i)
            used = width
    if boxes:
        ends.append(len(boxes))
    return tuple(ends)


def _trail(points, limit):
    n = len(points)
    if n < 2:
        return tuple(range(n))
    kept = [0]
    a, b = points[0]
    for i in range(1, n - 1):
        x, y = points[i]
        dx, dy = x - a, y - b
        if limit >= dx * dx + dy * dy:
            continue
        kept.append(i)
        a, b = x, y
    kept.append(n - 1)
    return tuple(kept)


def _queue(events, limit):
    dropped = []
    load = 0
    for i, (served, added) in enumerate(events):
        load -= served
        if load < 0:
            load = 0
        new = load + added
        if limit >= new:
            load = new
        else:
            dropped.append(i)
    return load, tuple(dropped)


def _kernel(kind):
    if kind == "layout":
        return _layout
    if kind == "trail":
        return _trail
    if kind == "queue":
        return _queue
    raise ValueError(kind)


def direct(payload):
    kind, data, queries = payload
    fn = _kernel(kind)
    return tuple(fn(data, q) for q in queries)


def _layout_index(boxes):
    prefix = (0, *accumulate(boxes))
    n = len(boxes)

    def solve(limit):
        ends = []
        i = 0
        while i < n:
            # Force at least one box even if it overflows.
            i = bisect_right(prefix, prefix[i] + limit, i + 2) - 1
            ends.append(i)
        return tuple(ends)

    return solve


def _trail_index(points, maximum):
    n = len(points)
    links = [None] * n

    def solve(limit):
        if n < 2:
            return tuple(range(n))
        kept = [0]
        i = 0
        while i < n - 1:
            if links[i] is None:
                # Only record highs can be the first point outside a radius.
                a, b = points[i]
                highs, positions = [], []
                best = -1
                for j in range(i + 1, n - 1):
                    x, y = points[j]
                    dx, dy = x - a, y - b
                    d = dx * dx + dy * dy
                    if d > best:
                        highs.append(d)
                        positions.append(j)
                        best = d
                        if best > maximum:
                            break
                positions.append(n - 1)
                links[i] = highs, positions
            highs, positions = links[i]
            i = positions[bisect_right(highs, limit)]
            kept.append(i)
        return tuple(kept)

    return solve


def _queue_index(events):
    # An unlimited replay locates the first rejected arrival for every limit.
    peaks, starts = [], []
    load = 0
    for i, (served, added) in enumerate(events):
        before = max(0, load - served)
        load = before + added
        if not peaks or load > peaks[-1]:
            peaks.append(load)
            starts.append((i, before))
    full = load

    def solve(limit):
        k = bisect_right(peaks, limit)
        if k == len(peaks):
            return full, ()
        first, load = starts[k]
        dropped = [first]
        for i in range(first + 1, len(events)):
            served, added = events[i]
            load -= served
            if load < 0:
                load = 0
            new = load + added
            if limit >= new:
                load = new
            else:
                dropped.append(i)
        return load, tuple(dropped)

    return solve


def _index(kind, data, queries):
    if kind == "layout":
        return _layout_index(data)
    if kind == "trail":
        return _trail_index(data, max(queries))
    if kind == "queue":
        return _queue_index(data)
    raise ValueError(kind)


def strong(payload):
    kind, data, queries = payload
    if not queries:
        return ()
    solve = _index(kind, data, queries)
    table = {q: solve(q) for q in set(queries)}
    return tuple(map(table.__getitem__, queries))


class _Limit:
    __slots__ = ("value", "stop")

    def __init__(self, value, stop):
        self.value, self.stop = value, stop

    def __ge__(self, threshold):
        if self.value >= threshold:
            return True
        if threshold < self.stop:
            self.stop = threshold
        return False


def _sweep(fn, kind, data, queries):
    distinct = sorted(set(queries))
    if not distinct:
        return ()
    ceiling = distinct[-1] + 1
    table = {}
    i = cold = 0
    while i < len(distinct):
        limit = _Limit(distinct[i], ceiling)
        answer = fn(data, limit)
        end = bisect_left(distinct, limit.stop, i + 1)
        for j in range(i, end):
            table[distinct[j]] = answer
        cold = cold + 1 if end == i + 1 else 0
        i = end
        if cold == 3 and i < len(distinct):
            solve = _index(kind, data, distinct)
            for j in range(i, len(distinct)):
                q = distinct[j]
                table[q] = solve(q)
            break
    return tuple(map(table.__getitem__, queries))


def optimized(payload):
    kind, data, queries = payload
    return _sweep(_kernel(kind), kind, data, queries)
