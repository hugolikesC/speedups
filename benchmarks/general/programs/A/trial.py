"""Check only edited slots against an immutable, ordered answer."""

from bisect import bisect_left, insort
from itertools import chain
from random import Random


# A height profile, in increasing horizontal coordinate.
def _upper(points):
    hull = []
    for point in points:
        x, y = point
        while len(hull) >= 2:
            a, b = hull[-2]
            u, v = hull[-1]
            if (v - b) * (x - u) > (y - v) * (u - a):
                break
            hull.pop()
        hull.append(point)
    return tuple(hull)


def _profile(config, rows):
    return _upper(enumerate(rows))


def _below(config, hull, i, old, new):
    j = bisect_left(hull, (i,))
    x, y = hull[j]
    if x == i:
        return new == y
    a, b = hull[j - 1]
    return (new - b) * (x - a) <= (y - b) * (i - a)


def _repair_profile(config, rows, hull, i):
    j = bisect_left(hull, (i,))
    x, y = hull[j]
    if x != i or rows[i] > y:
        # Raising a point cannot expose another previously hidden point.
        candidates = hull[:j] + ((i, rows[i]),) + hull[j + (x == i):]
        return _upper(candidates)
    # Lowering a vertex preserves every other strict vertex. Only the
    # span between its two neighbors can expose hidden samples.
    left, right = max(0, j - 1), min(len(hull), j + 2)
    start, stop = hull[left][0], hull[right - 1][0] + 1
    part = _upper(enumerate(rows[start:stop], start))
    return hull[:left] + part + hull[right:]


def _profile_blocks(config, initial, batches):
    width = 16
    points = list(enumerate(initial))
    parts = [_upper(points[i:i + width]) for i in range(0, len(points), width)]
    current = _upper(chain.from_iterable(parts))
    results = [current]
    for batch in batches:
        dirty = set()
        for i, y in batch:
            points[i] = i, y
            dirty.add(i // width)
        changed = False
        for block in dirty:
            start = block * width
            fresh = _upper(points[start:start + width])
            if fresh != parts[block]:
                parts[block] = fresh
                changed = True
        if changed:
            current = _upper(chain.from_iterable(parts))
        results.append(current)
    return tuple(results)


# Each dependency (destination, source, lag) enforces a lower bound.
def _times(count, rows):
    ready = [0] * count
    for v, u, lag in rows:
        t = ready[u] + lag
        if t > ready[v]:
            ready[v] = t
    return tuple(ready)


def _slack(count, ready, i, old, new):
    v, u, lag = old
    return old == new or (ready[u] + lag < ready[v] and ready[new[1]] + new[2] <= ready[v])


def _from_task(rows, current, v):
    start = bisect_left(rows, (v,))
    stop = bisect_left(rows, (v + 1,), start)
    best = 0
    for _, u, lag in rows[start:stop]:
        t = current[u] + lag
        if t > best:
            best = t
    if best == current[v]:
        return current
    # Earlier times are still exact. A later task may depend on v.
    ready = [0] * len(current)
    ready[:v] = current[:v]
    ready[v] = best
    for dest, u, lag in rows[stop:]:
        t = ready[u] + lag
        if t > ready[dest]:
            ready[dest] = t
    return tuple(ready)


def _repair_time(count, rows, current, i):
    return _from_task(rows, current, rows[i][0])


def _times_by_task(count, initial, batches):
    rows = list(initial)
    current = _times(count, rows)
    results = [current]
    for batch in batches:
        dirty = set()
        for i, edge in batch:
            rows[i] = edge
            dirty.add(edge[0])
        for v in sorted(dirty):
            updated = _from_task(rows, current, v)
            if updated is not current:
                current = updated
                break
        results.append(current)
    return tuple(results)


# The first matching lines and their first byte offsets.
def _matches(config, rows):
    term, limit = config
    if not limit:
        return ()
    hits = []
    for i, line in enumerate(rows):
        position = line.find(term)
        if position >= 0:
            hits.append((i, position))
            if len(hits) == limit:
                break
    return tuple(hits)


def _same_match(config, hits, i, old, new):
    term, limit = config
    return (not limit or (len(hits) == limit and i > hits[-1][0]) or
            old.find(term) == new.find(term))


def _repair_match(config, rows, hits, i):
    term, limit = config
    j = bisect_left(hits, (i,))
    occupied = j < len(hits) and hits[j][0] == i
    pos = rows[i].find(term)
    if pos >= 0:
        return (hits[:j] + ((i, pos),) + hits[j + occupied:])[:limit]
    result = hits[:j] + hits[j + 1:]
    if len(hits) == limit:
        # A removed hit can expose one line beyond the previous cutoff.
        for k in range(hits[-1][0] + 1, len(rows)):
            pos = rows[k].find(term)
            if pos >= 0:
                return result + ((k, pos),)
    return result


def _match_index(config, initial, batches):
    term, limit = config
    if not limit:
        return ((),) + tuple(() for _ in batches)
    positions = [line.find(term) for line in initial]
    hits = [i for i, p in enumerate(positions) if p >= 0]
    current = tuple((i, positions[i]) for i in hits[:limit])
    results = [current]
    for batch in batches:
        changed = False
        for i, line in batch:
            before = positions[i]
            after = line.find(term)
            if after == before:
                continue
            positions[i] = after
            if before < 0:
                insort(hits, i)
            elif after < 0:
                hits.pop(bisect_left(hits, i))
            if len(current) < limit or i <= current[-1][0]:
                changed = True
        if changed:
            current = tuple((i, positions[i]) for i in hits[:limit])
        results.append(current)
    return tuple(results)


_METHODS = {
    "profile": (_profile, _below, _repair_profile, _profile_blocks),
    "schedule": (_times, _slack, _repair_time, _times_by_task),
    "search": (_matches, _same_match, _repair_match, _match_index),
}


def direct(payload):
    kind, config, initial, batches = payload
    solve = _METHODS[kind][0]
    rows = list(initial)
    results = [solve(config, rows)]
    for batch in batches:
        for index, value in batch:
            rows[index] = value
        results.append(solve(config, rows))
    return tuple(results)


def strong(payload):
    kind, config, initial, batches = payload
    return _METHODS[kind][3](config, initial, batches)


def optimized(payload):
    """Prove every change harmless except, at most, one to repair last."""
    kind, config, initial, batches = payload
    solve, preserves, repair, incremental = _METHODS[kind]
    rows = list(initial)
    answer = solve(config, rows)
    results = [answer]
    missed = False
    stream = iter(batches)
    for batch in stream:
        # No intermediate answer is required inside one batch. Only the
        # final assignment to each slot can affect its outcome.
        local = 8 * len(batch) <= len(rows)
        writes = dict(batch).items() if local and len(batch) > 1 else batch
        pending = None
        for i, value in writes:
            if local and not preserves(config, answer, i, rows[i], value):
                if pending is None:
                    pending = i
                else:
                    local = False
            rows[i] = value
        if local:
            if pending is not None:
                answer = repair(config, rows, answer, pending)
            missed = False
        elif missed:
            # Start the index at this revision, consuming only the live stream.
            results.extend(incremental(config, rows, stream))
            break
        else:
            answer = solve(config, rows)
            missed = True
        results.append(answer)
    return tuple(results)


def _terrain(rng):
    n = 240
    heights = [900 + 2 * i - (i - n // 2) ** 2 // 54 + int(750 * rng.random())
               for i in range(n)]
    initial = tuple(heights)
    batches = []
    for tick in range(14):
        edits = []
        for j in range(3):
            i = 0 if (tick, j) == (7, 0) else int(n * rng.random())
            heights[i] += int(61 * rng.random()) - 30
            edits.append((i, heights[i]))
        batches.append(tuple(edits))
    return "profile", None, initial, tuple(batches)


def _schedule(rng):
    count = 48
    edges = []
    for v in range(1, count):
        for u in range(max(0, v - 10), v):
            lag = 10 + int(17 * rng.random()) if u == v - 1 else int(29 * rng.random())
            edges.append((v, u, lag))
    batches = []
    for tick in range(14):
        edits = []
        for j in range(3):
            v = 10 + int((count - 10) * rng.random())
            gap = 1 if (tick, j) == (6, 0) else 2 + int(9 * rng.random())
            # Destination v has ten incoming edges in increasing source order.
            index = 45 + (v - 10) * 10 + 10 - gap
            edits.append((index, (v, v - gap, int(29 * rng.random()))))
        batches.append(tuple(edits))
    return "schedule", count, tuple(edges), tuple(batches)


def _document(rng, moving):
    term = b"[todo]"
    n, stride = 576, 24
    marked = tuple(i + int(stride * rng.random()) for i in range(0, n, stride))
    lines = []
    for i in range(n):
        text = b"section %04d " % i + b"notes " * (3 + int(10 * rng.random()))
        if i in marked:
            text += term
        lines.append(text + b"review the draft")
    batches = []
    for tick in range(16):
        edits = []
        for j in range(2):
            if moving or (j == 0 and tick == 7):
                i = marked[j]
                line = b"item " + b"." * (tick + j + 1) + term + b" check references"
            else:
                i = int(n * rng.random())
                line = b"section %04d revised " % i + b"notes " * (1 + int(12 * rng.random()))
            edits.append((i, line))
        batches.append(tuple(edits))
    return "search", (term, 5), tuple(lines), tuple(batches)


def cases(seed):
    rng = Random(seed)
    return {"first": _terrain(rng), "second": _schedule(rng),
            "third": _document(rng, False), "adverse": _document(rng, True)}


def label():
    return ("Upper envelope of revised terrain elevations",
            "Earliest start times after dependency delays change",
            "First matching lines after scattered document edits",
            "First matching lines with repeated edits to an early match")
