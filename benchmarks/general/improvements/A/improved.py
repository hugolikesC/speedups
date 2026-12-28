"""Maintain the visible answer and just enough information about its alternatives."""

from bisect import bisect_left
from heapq import heappop, heappush
from itertools import chain


def _upper(points):
    hull = []
    for point in points:
        x, y = point
        while len(hull) > 1:
            a, b = hull[-2]
            c, d = hull[-1]
            if (d - b) * (x - c) > (y - d) * (c - a):
                break
            hull.pop()
        hull.append(point)
    return tuple(hull)


def _records(values, origin, step):
    """Strict running highs, found backwards by shrinking prefix maxima."""
    saved = []
    while values:
        top = max(values)
        i = values.index(top)
        saved.append((origin + i * step, top))
        if 4 * i > 3 * len(values):
            # A slow contraction could make repeated maxima quadratic.
            prefix = []
            best = values[0] - 1
            for j, y in enumerate(values[:i]):
                if y > best:
                    best = y
                    prefix.append((origin + j * step, y))
            prefix.extend(reversed(saved))
            return prefix
        values = values[:i]
    saved.reverse()
    return saved


def _roof(values, start):
    if not values:
        return ()
    left = _records(values, start, 1)
    peak = left[-1][0] - start
    right = _records(values[:peak:-1], start + len(values) - 1, -1)
    left.extend(reversed(right))
    return _upper(left)


def _expose(points, roof, a, u, b, v):
    """Append just the interior vertices strictly above the replacement chord."""
    width, rise = b - a, v - u
    lo, hi = 0, len(roof) - 1
    # Along a concave chain the slope minus the chord slope decreases.
    # Locate a maximum of the vertical separation, then walk its positive run.
    while lo < hi:
        mid = (lo + hi) // 2
        x, y = roof[mid]
        p, q = roof[mid + 1]
        if (q - y) * width > rise * (p - x):
            lo = mid + 1
        else:
            hi = mid
    x, y = roof[lo]
    if (y - u) * width <= rise * (x - a):
        return
    while lo:
        x, y = roof[lo - 1]
        if (y - u) * width <= rise * (x - a):
            break
        lo -= 1
    while hi + 1 < len(roof):
        x, y = roof[hi + 1]
        if (y - u) * width <= rise * (x - a):
            break
        hi += 1
    points.extend(roof[lo:hi + 1])


def _profile(initial, batches):
    rows = list(initial)
    hull = _roof(rows, 0)
    replies = [hull]
    # For selected gaps retain the hull without either endpoint.
    inside = {}
    for batch in batches:
        edits = {}
        raised = []
        opened = set()
        writes = dict(batch).items() if len(batch) > 1 else batch
        for i, y in writes:
            if rows[i] == y:
                continue
            rows[i] = y
            j = bisect_left(hull, (i,))
            b, v = hull[j]
            if b == i:
                edits[j] = (i, y)
                if y < v:
                    if j:
                        opened.add(j)
                    if j + 1 < len(hull):
                        opened.add(j + 1)
            else:
                inside.pop(j, None)
                a, u = hull[j - 1]
                if (y - u) * (b - a) > (v - u) * (i - a):
                    raised.append((j, i, y))

        if edits or raised:
            points = list(hull)
            for j, point in edits.items():
                points[j] = point
            # Evaluate every reopened gap in the final batch state. Any
            # raises there are already included in this interior solve.
            for j in opened:
                a, u = points[j - 1]
                b, v = points[j]
                if b == a + 1:
                    continue
                if j not in inside:
                    inside[j] = _roof(rows[a + 1:b], a + 1)
                _expose(points, inside[j], a, u, b, v)
            for j, x, y in raised:
                if j not in opened:
                    points.append((x, y))
            extra = len(points) != len(hull)
            if extra:
                points.sort()
            revised = _upper(points)
            # Every old x is a candidate. With no extras and no loss of
            # vertices, gap indices and endpoint x positions persist.
            if extra or len(revised) != len(hull):
                inside.clear()
            hull = revised
        replies.append(hull)
    return tuple(replies)


def _schedule(count, initial, batches):
    edges = list(initial)
    times = [0] * count
    owner = [-1] * count
    other = [0] * count
    for i, (v, u, lag) in enumerate(initial):
        t = times[u] + lag
        if t >= times[v]:
            other[v] = times[v]
            times[v] = t
            owner[v] = i
        elif t > other[v]:
            other[v] = t
    answer = tuple(times)
    replies = [answer]
    size = len(edges)
    for batch in batches:
        first, last = count, -1
        # All arrivals here use the old source times. Keep one candidate
        # and an upper bound for every other candidate at each destination.
        for i, edge in batch:
            v, u, lag = edge
            edges[i] = edge
            t = times[u] + lag
            if i == owner[v]:
                if t == times[v]:
                    continue
            elif t <= times[v]:
                if t > other[v]:
                    other[v] = t
                continue
            else:
                # A new violation can be made the candidate immediately.
                # The former owner may itself already have been edited.
                _, p, delay = edges[owner[v]]
                other[v] = max(other[v], times[p] + delay)
                owner[v] = i
            if v < first:
                first = v
            if v > last:
                last = v

        if first < count:
            rise = 0
            changed = False
            for v in range(first, count):
                chosen = owner[v]
                if chosen < 0:
                    continue
                _, u, lag = edges[chosen]
                best = times[u] + lag
                bound = other[v] + rise
                if best < bound:
                    # Rebuild just this group, starting at its known row.
                    # Destinations are contiguous and fixed by the contract.
                    bound = 0
                    for step in (-1, 1):
                        i = chosen + step
                        while 0 <= i < size and edges[i][0] == v:
                            _, p, delay = edges[i]
                            t = times[p] + delay
                            if t > best:
                                bound = best
                                best = t
                                owner[v] = i
                            elif t > bound:
                                bound = t
                            i += step
                other[v] = bound
                if best != times[v]:
                    delta = best - times[v]
                    if delta > rise:
                        rise = delta
                    times[v] = best
                    changed = True
                elif not changed and v >= last:
                    break
            if changed:
                answer = tuple(times)
        replies.append(answer)
    return tuple(replies)


def _search(config, initial, batches):
    term, limit = config
    n = len(initial)
    if not limit or not term or not n:
        answer = tuple((i, 0) for i in range(min(limit, n))) if not term else ()
        return tuple(answer for _ in chain(((),), batches))

    # Only visible matches are maintained eagerly, in line order.
    hits = {}
    waiting = {}
    reserve = []
    unseen = enumerate(initial)
    scanned = cutoff = -1
    replies = []
    for batch in chain(((),), batches):
        changed = not replies
        reorder = False
        writes = dict(batch).items() if len(batch) > 1 else batch
        for i, line in writes:
            if i > cutoff:
                if i <= scanned and i not in waiting:
                    heappush(reserve, i)
                waiting[i] = line
                continue
            old = hits.get(i)
            pos = line.find(term)
            if pos < 0:
                if old is None:
                    continue
                del hits[i]
            else:
                if old is None:
                    reorder = True
                elif old[1] == pos:
                    continue
                hits[i] = (i, pos)
            changed = True

        if changed:
            if reorder:
                ordered = sorted(hits.values())
                hits = {p[0]: p for p in ordered[:limit]}
                for p in ordered[limit:]:
                    heappush(reserve, p[0])
                    waiting[p[0]] = p

            # Previously inspected lines outside the visible prefix are
            # known misses unless evicted or written since inspection.
            while len(hits) < limit and reserve:
                i = heappop(reserve)
                item = waiting.pop(i)
                if isinstance(item, bytes):
                    pos = item.find(term)
                    if pos < 0:
                        continue
                    item = (i, pos)
                hits[i] = item
            if len(hits) < limit:
                for scanned, line in unseen:
                    if waiting:
                        line = waiting.pop(scanned, line)
                    pos = line.find(term)
                    if pos >= 0:
                        hits[scanned] = (scanned, pos)
                        if len(hits) == limit:
                            break
            answer = tuple(hits.values())
            cutoff = answer[-1][0] if len(answer) == limit else n - 1
        replies.append(answer)
    return tuple(replies)


def improved(payload):
    kind, config, initial, batches = payload
    if kind == "profile":
        return _profile(initial, batches)
    if kind == "schedule":
        return _schedule(config, initial, batches)
    if kind == "search":
        return _search(config, initial, batches)
    raise ValueError(kind)
