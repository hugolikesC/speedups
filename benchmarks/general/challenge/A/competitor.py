"""Independent sparse-update algorithms for profiles, schedules and searches."""

from bisect import bisect_left
from itertools import chain, pairwise


def _anchors(heights):
    """Retain record highs from both ends. Guard every omitted point."""
    bounds = [None] * len(heights)
    if not heights:
        return [], bounds
    peak = max(heights)
    left = []
    best = heights[0] - 1
    for summit, value in enumerate(heights):
        if value > best:
            left.append(summit)
            best = value
            if best == peak:
                break
        else:
            bounds[summit] = best

    right = []
    best = heights[-1] - 1
    for i in range(len(heights) - 1, summit, -1):
        value = heights[i]
        if value > best:
            right.append(i)
            best = value
        else:
            bounds[i] = best
    left.extend(reversed(right))
    return left, bounds


def _roof(heights, anchors, bounds):
    path = []
    for x in anchors:
        y = heights[x]
        while len(path) > 1:
            a, h = path[-2]
            b, k = path[-1]
            rise = (y - h) * (b - a)
            if (k - h) * (x - a) > rise:
                break
            # Even if a or x is later removed, the finished roof is at
            # least as high as their chord over b. Round toward minus infinity.
            bounds[b] = h + rise // (x - a)
            path.pop()
        path.append((x, y))
    if len(path) != len(anchors):
        anchors[:] = [i for i, _ in path]
    return tuple(path)


def _terrain(initial, batches):
    heights = list(initial)
    anchors, bounds = _anchors(heights)
    roof = _roof(heights, anchors, bounds)
    answers = [roof]
    for batch in batches:
        moved = False
        lowered, extra = [], []
        for i, value in batch:
            old = heights[i]
            heights[i] = value
            if value == old:
                continue
            bound = bounds[i]
            if bound is None:
                moved = True
                if value < old:
                    lowered.append(i)
            elif value > bound:
                extra.append(i)

        if lowered:
            # Only gaps incident to a lowered old vertex can lose coverage.
            fallen = set(lowered)
            for a, b in pairwise(anchors):
                if a not in fallen and b not in fallen:
                    continue
                level = min(heights[a], heights[b])
                for i in range(a + 1, b):
                    if heights[i] > level:
                        extra.append(i)
                    else:
                        bounds[i] = level

        if extra:
            for i in set(extra):
                bounds[i] = None
                anchors.append(i)
            anchors.sort()
        if moved or extra:
            roof = _roof(heights, anchors, bounds)
        answers.append(roof)
    return tuple(answers)


def _schedule(count, initial, batches):
    edges = list(initial)
    times = [0] * count
    for v, u, delay in initial:
        arrival = times[u] + delay
        if arrival > times[v]:
            times[v] = arrival

    answer = tuple(times)
    answers = [answer]
    for batch in batches:
        first = count
        for i, edge in batch:
            old = edges[i]
            edges[i] = edge
            v, u, delay = edge
            if v >= first:
                continue
            # No new violation and no loss of a tight incoming edge before first.
            arrival = times[u] + delay
            start = times[v]
            if arrival > start or (arrival < start and times[old[1]] + old[2] == start):
                first = v
        if first < count:
            times[first:] = [0] * (count - first)
            begin = bisect_left(edges, (first,))
            for v, u, delay in edges[begin:]:
                arrival = times[u] + delay
                if arrival > times[v]:
                    times[v] = arrival
            answer = tuple(times)
        answers.append(answer)
    return tuple(answers)


def _search(config, initial, batches):
    term, limit = config
    if not limit:
        return tuple(() for _ in chain(((),), batches))
    lines = list(initial)
    unseen = enumerate(lines)
    last = -1
    hits = []
    answers = []
    for batch in chain(((),), batches):
        changed = not answers
        for i, line in batch:
            lines[i] = line
            if i > last:
                continue
            pos = line.find(term)
            j = bisect_left(hits, (i,))
            if j == len(hits) or hits[j][0] != i:
                if pos < 0:
                    continue
                hits.insert(j, (i, pos))
            elif pos < 0:
                hits.pop(j)
            elif pos != hits[j][1]:
                hits[j] = (i, pos)
            else:
                continue
            if j < limit:
                changed = True

        if changed:
            # The iterator sees current rows at every unvisited position.
            if len(hits) < limit:
                for last, line in unseen:
                    pos = line.find(term)
                    if pos >= 0:
                        hits.append((last, pos))
                        if len(hits) == limit:
                            break
            answer = tuple(hits[:limit])
        answers.append(answer)
    return tuple(answers)


def competitor(payload):
    kind, config, initial, batches = payload
    if kind == "profile":
        return _terrain(initial, batches)
    if kind == "schedule":
        return _schedule(config, initial, batches)
    if kind == "search":
        return _search(config, initial, batches)
    raise ValueError(kind)
