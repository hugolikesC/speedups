"""Sparse revisions of immutable reports. Pure functions, Python 3.10+."""

from bisect import bisect_left, bisect_right
from heapq import heappop, heappush
from itertools import chain


# Minimal upper concave envelope of heights at integer positions.
def _chain(points):
    vertices = []
    for point in points:
        x, y = point
        while len(vertices) > 1:
            a, b = vertices[-2]
            c, d = vertices[-1]
            if (d-b)*(x-c) > (y-d)*(c-a):
                break
            vertices.pop()
        vertices.append(point)
    return tuple(vertices)


def _profile(rows):
    return _chain(enumerate(rows))


def _below(rows, hull, i):
    j = bisect_left(hull, (i,))
    right, high = hull[j]
    if right == i:
        return rows[i] == high
    left, low = hull[j-1]
    return (rows[i]-low)*(right-left) <= (high-low)*(i-left)


def _support(rows, hull, failed):
    """A falling vertex can expose points under its two adjacent chords."""
    points = dict(hull)
    for i, _ in failed:
        if i < 0:
            i += len(rows)
        height = rows[i]
        if i in points and height < points[i]:
            j = bisect_left(hull, (i,))
            a = hull[j-1][0] + 1 if j else 0
            b = hull[j+1][0] if j+1 < len(hull) else len(rows)
            if len(points) + b-a >= len(rows):
                return _profile(rows)
            points.update(enumerate(rows[a:b], a))
        else:
            points[i] = height
    return _chain(sorted(points.items()))


# Minimum remaining time to stop zero. Edges have offsets -1, +1, -3.
def _travel(rows, parent=None):
    n = len(rows)
    d = [None] * n
    d[0] = 0
    work = [(0, 0)]
    while work:
        cost, v = heappop(work)
        if cost != d[v]:
            continue
        for mode, u in enumerate(((v+1) % n, (v-1) % n, (v+3) % n)):
            t = cost + rows[u][mode]
            if d[u] is None or t < d[u]:
                d[u] = t
                heappush(work, (t, u))
                if parent is not None:
                    parent[u] = mode
    return tuple(d)


def _tight(rows, d, i):
    if not i:
        return True
    n = len(rows)
    a, b, c = rows[i]
    u, v, w = i-1, (i+1) % n, (i-3) % n
    x, y, z = a+d[u], b+d[v], c+d[w]
    old = d[i]
    if min(x, y, z) != old:
        return False
    # A tight zero-cost cycle alone is insufficient evidence of a route.
    return ((old == x and (a > 0 or u == 0)) or
            (old == y and (b > 0 or v == 0)) or
            (old == z and (c > 0 or w == 0)))


# Greedy line ends at width 72 with one space between adjacent words.
def _wrap(rows):
    ends, used = [], 0
    for i, width in enumerate(rows):
        if used + width > 72:
            ends.append(i)
            used = 0
        used += width + 1
    if rows:
        ends.append(len(rows))
    return tuple(ends)


def _fits(rows, start, end):
    used = sum(rows[start:end]) + end - start
    return used <= 73 and (end == len(rows) or used + rows[end] > 72)


def _line(rows, ends, i):
    j = bisect_right(ends, i)
    start = ends[j-1] if j else 0
    if not _fits(rows, start, ends[j]):
        return False
    if j and start == i:
        return _fits(rows, ends[j-2] if j > 1 else 0, start)
    return True


def _reflow(rows, ends, edits):
    """Restart near the first edit and stop on resynchronizing past the last."""
    n = len(rows)
    first, last = n, -1
    for i, _ in edits:
        if i < 0:
            i += n
        if i < first:
            first = i
        if i > last:
            last = i
    line = bisect_right(ends, first)
    if line and ends[line-1] == first:
        line -= 1
    start = ends[line-1] if line else 0
    changed, used = [], 0
    for i in range(start, n):
        w = rows[i]
        if used + w > 72:
            if i > last:
                j = bisect_left(ends, i, line)
                if ends[j] == i:
                    if j == line and not changed:
                        return ends
                    return ends[:line] + tuple(changed) + ends[j:]
            changed.append(i)
            used = 0
        used += w + 1
    changed.append(n)
    return ends[:line] + tuple(changed)


# Priority order with ties resolved by original index.
def _rank(rows):
    return tuple(sorted(range(len(rows)), key=rows.__getitem__))


def _ordered(rows, order, i):
    p = order.index(i)
    key = rows[i], i
    if p:
        j = order[p-1]
        if (rows[j], j) > key:
            return False
    if p+1 < len(order):
        j = order[p+1]
        if (rows[j], j) < key:
            return False
    return True


# Every operation supplies a solver, a local proof and optional cheaper repair.
_RULES = {
    "profile": (_profile, _below, _support),
    "travel": (_travel, _tight, None),
    "wrap": (_wrap, _line, _reflow),
    "rank": (_rank, _ordered, None),
}


def direct(payload):
    kind, initial, batches = payload
    solve = _RULES[kind][0]
    rows = list(initial)
    history = [solve(rows)]
    for edits in batches:
        for i, value in edits:
            rows[i] = value
        history.append(solve(rows))
    return tuple(history)


def optimized(payload):
    """Commit the whole batch first, then verify the affected conditions."""
    kind, initial, batches = payload
    solve, valid, repair = _RULES[kind]
    n = len(initial)
    # Bound even a linear position search to eight scans. Always try one.
    budget = max(1, min(8, n // 8))
    rows = list(initial)
    answer = solve(rows)
    history = [answer]
    for edits in batches:
        for i, value in edits:
            rows[i] = value
        if len(edits) > budget:
            answer = solve(rows)
        else:
            failed = None
            for edit in edits:
                i = edit[0]
                if not valid(rows, answer, i if i >= 0 else n+i):
                    if repair is None:
                        answer = solve(rows)
                        break
                    if failed is None:
                        failed = []
                    failed.append(edit)
            if failed:
                answer = repair(rows, answer, failed)
        history.append(answer)
    return tuple(history)


# Independent incremental controls. No precomputed state enters the job.
def _blocks(initial, batches):
    rows = list(initial)
    size = 16

    def block(start):
        return _chain(enumerate(rows[start:start+size], start))

    parts = [block(i) for i in range(0, len(rows), size)]
    answer = _chain(chain.from_iterable(parts))
    history = [answer]
    for edits in batches:
        dirty = set()
        for i, value in edits:
            rows[i] = value
            dirty.add((i if i >= 0 else len(rows)+i) // size)
        changed = False
        for j in dirty:
            update = block(j*size)
            if update != parts[j]:
                parts[j] = update
                changed = True
        if changed:
            answer = _chain(chain.from_iterable(parts))
        history.append(answer)
    return tuple(history)


def _tree(initial, batches):
    # Keep a real shortest-path tree while it still attains feasible labels.
    rows = list(initial)
    n = len(rows)
    parent = [0] * n
    d = _travel(rows, parent)
    history = [d]
    for edits in batches:
        keep = True
        for i, costs in edits:
            if i < 0:
                i += n
            old = rows[i]
            rows[i] = costs
            if keep and i:
                a, b, c = costs
                k = parent[i]
                keep = (costs[k] == old[k] and a + d[i-1] >= d[i] and
                        b + d[(i+1) % n] >= d[i] and c + d[(i-3) % n] >= d[i])
        if not keep:
            d = _travel(rows, parent)
        history.append(d)
    return tuple(history)


def _layout(initial, batches):
    rows = list(initial)
    ends = _wrap(rows)
    history = [ends]
    for edits in batches:
        for i, width in edits:
            rows[i] = width
        if edits:
            ends = _reflow(rows, ends, edits)
        history.append(ends)
    return tuple(history)


def _warm_sort(initial, batches):
    n = len(initial)
    keys = [v*n+i for i, v in enumerate(initial)]
    key = keys.__getitem__
    order = tuple(sorted(range(n), key=key))
    history = [order]
    for edits in batches:
        for i, priority in edits:
            keys[i] = priority*n + (i if i >= 0 else n+i)
        order = tuple(sorted(order, key=key))
        history.append(order)
    return tuple(history)


_CONTROLS = {"profile": _blocks, "travel": _tree, "wrap": _layout, "rank": _warm_sort}


def strong(payload):
    kind, initial, batches = payload
    return _CONTROLS[kind](initial, batches)


def label():
    return ("Upper clearance profile after individual survey corrections",
            "Minimum travel times during local and express service changes",
            "Line breaks after replacements in a catalogue description",
            "Dispatch order during repeated priority changes")


def cases(seed):
    # Fixed integer arithmetic keeps fixtures independent of Python RNG versions.
    state = seed & 0xffffffff

    def pick(limit):
        nonlocal state
        state = (1664525*state + 1013904223) & 0xffffffff
        return (state*limit) >> 32

    n = 192
    heights = tuple(180 + pick(140) + min(i, n-1-i)//4 for i in range(n))
    changes = []
    left, right = list(range(1, 90)), list(range(100, n-1))
    for t in range(20):
        if t == 12:
            changes.append(((90 + pick(10), 400 + pick(12)),))
        else:
            i, j = left.pop(pick(len(left))), right.pop(pick(len(right)))
            changes.append(((i, heights[i] + 1 + pick(4)),
                            (j, heights[j] - 1 - pick(4))))
    profile = "profile", heights, tuple(changes)

    # Express trips combine three local segments. Sometimes a local stop
    # incurs a delay and the corresponding express drops its waiting time.
    n = 96
    local = tuple(2 + pick(4) for _ in range(n))
    other = tuple(5 + pick(5) for _ in range(n))
    express = tuple(local[i] + local[i-1] + local[i-2] for i in range(n))
    times = tuple((local[i], other[i], express[i] + 1 + pick(3)) for i in range(n))
    changes = []
    outbound, inbound = list(range(6, n//3+1)), list(range(n//2, n))
    for t in range(20):
        if t % 3 == 0:
            i = outbound.pop(pick(len(outbound)))
            changes.append(((i, (local[i] + 1, other[i], express[i])),))
        elif t == 10:
            i = 1 + pick(3)
            changes.append(((i, (local[i] - 1, other[i], express[i] + 2)),))
        else:
            i = inbound.pop(pick(len(inbound)))
            a, b, c = times[i]
            changes.append(((i, (a, b, c + 1 + pick(3))),))
    travel = "travel", times, tuple(changes)

    n = 360
    words = tuple(2 + pick(9) for _ in range(n))
    changes = []
    available = list(range(n))
    for t in range(20):
        i = available.pop(pick(len(available)))
        if t % 4:
            j = available.pop(pick(len(available)))
            changes.append(((i, words[i] + 1), (j, words[j] - 1)))
        else:
            changes.append(((i, words[i] + 1),))
    wrap = "wrap", words, tuple(changes)

    n = 192
    priorities = tuple(pick(512) for _ in range(n))
    changes = []
    live = list(priorities)
    for t in range(20):
        edits = []
        available = list(range(n))
        for _ in range(36 if t % 4 == 0 else 2):
            i = available.pop(pick(len(available)))
            live[i] = (live[i] + 1 + pick(511)) % 512
            edits.append((i, live[i]))
        changes.append(tuple(edits))
    rank = "rank", priorities, tuple(changes)
    return {"first": profile, "second": travel, "third": wrap, "adverse": rank}
