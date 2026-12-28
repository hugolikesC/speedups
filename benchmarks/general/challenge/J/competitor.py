"""Online revisions of four kinds of ordered reports. Python 3.10+."""

from bisect import bisect_left, bisect_right
from operator import itemgetter


def _prune(points):
    """Delete a middle point if it is on or below the longer chord."""
    out = []
    for point in points:
        x, y = point
        while len(out) >= 2:
            a, h = out[-2]
            b, k = out[-1]
            if (k - h) * (x - a) > (y - h) * (b - a):
                break
            out.pop()
        out.append(point)
    return tuple(out)


def _envelope(rows, offset=0):
    # Before the peak a non-record is covered by a previous high and
    # the peak. The same test applies from the other end.
    n = len(rows)
    if n < 3:
        return tuple(enumerate(rows, offset))
    peak = max(rows)
    middle = rows.index(peak)
    points = []
    if middle:
        high = rows[0]
        points.append((offset, high))
        for i in range(1, middle):
            if rows[i] > high:
                high = rows[i]
                points.append((i + offset, high))
    points.append((middle + offset, peak))
    if middle < n - 1:
        high = rows[-1]
        back = [(n - 1 + offset, high)]
        for i in range(n - 2, middle, -1):
            if rows[i] > high:
                high = rows[i]
                back.append((i + offset, high))
        points.extend(reversed(back))
    return _prune(points)


def _profiles(initial, batches):
    rows = list(initial)
    n = len(rows)
    report = _envelope(rows)
    xs = tuple(map(itemgetter(0), report))
    history = [report]
    limit = max(2, n // 8)
    for batch in batches:
        rebuild = len(batch) > limit
        first, last = len(xs), -1
        extend = False
        for i, height in batch:
            if i < 0:
                i += n
            old = rows[i]
            rows[i] = height
            if rebuild or height == old:
                continue
            j = bisect_left(xs, i)
            b, k = report[j]
            if i == b:
                if height < k:
                    first = min(first, j)
                    last = max(last, j)
                elif height > k:
                    extend = True
            elif height > old:
                a, h = report[j - 1]
                if (height - h) * (b - a) > (k - h) * (i - a):
                    extend = True
        if rebuild or (extend and last >= 0):
            report = _envelope(rows)
        elif last >= 0:
            # Surviving old vertices still admit strict supporting lines.
            a = max(first - 1, 0)
            b = min(last + 1, len(xs) - 1)
            patch = _envelope(rows[xs[a]:xs[b] + 1], xs[a])
            report = report[:a] + patch + report[b + 1:]
        elif extend:
            # No support fell. All old chords still bound omitted points.
            points = dict(report)
            for i, _ in batch:
                points[i if i >= 0 else n + i] = rows[i]
            report = _prune(sorted(points.items()))
        else:
            history.append(report)
            continue
        xs = tuple(map(itemgetter(0), report))
        history.append(report)
    return tuple(history)


def _finish_times(rows, d):
    """Compress a run of forward steps and its first backward edge."""
    n = len(rows)
    # All compressed steps decrease the index except those using the
    # express arcs at stops 1 and 2. A simple path uses each at most once.
    for _ in range(3):
        changed = False
        for i in range(1, n):
            a, b, c = rows[i]
            best = min(a + d[i - 1], c + d[i - 3])
            if i + 1 < n:
                best = min(best, b + rows[i + 1][2] + d[i - 2])
                if i + 2 < n:
                    best = min(best, b + rows[i + 1][1] + rows[i + 2][2] + d[i - 1])
            if best < d[i]:
                d[i] = best
                changed = True
        if not changed:
            break
    return tuple(d)


def _initial_times(rows):
    # First use only nonwrapping backward arcs. Record where the solution
    # drops, the only possible violations for a nonwrapping forward step.
    n = len(rows)
    d = [0] * n
    turns = []
    for i in range(1, min(3, n)):
        d[i] = rows[i][0] + d[i - 1]
    for i in range(3, n):
        a, _, c = rows[i]
        prev = d[i - 1]
        local, express = prev + a, d[i - 3] + c
        if express < local:
            d[i] = express
            if express < prev:
                turns.append(i - 1)
        else:
            d[i] = local

    # Pure forward routes can improve labels without violating any
    # nonwrapping backward inequality. Stop early if there were no drops.
    cost = 0
    for i in range(n - 1, 0, -1):
        cost += rows[i][1]
        if cost < d[i]:
            d[i] = cost
        elif not turns:
            break
    for i in turns:
        if rows[i][1] + d[i + 1] < d[i]:
            return _finish_times(rows, d)
    # Only the first two express arcs can wrap past zero.
    for i in range(1, min(3, n)):
        if rows[i][2] + d[i - 3] < d[i]:
            return _finish_times(rows, d)
    return tuple(d)


def _routes(initial, batches):
    rows = list(initial)
    n = len(rows)
    d = _initial_times(rows)
    history = [d]
    for batch in batches:
        for i, costs in batch:
            rows[i] = costs
        for i, _ in batch:
            if i < 0:
                i += n
            if i == 0:
                continue
            a, b, c = rows[i]
            value = min(a + d[i - 1], b + d[i + 1 - n], c + d[i - 3])
            if value != d[i] or not (a and b and c):
                # A zero-cost tie could have lost its route to the depot.
                d = _initial_times(rows)
                break
        history.append(d)
    return tuple(history)


def _layout(rows):
    ends, room = [], []
    free = 73
    for i, width in enumerate(rows):
        if free <= width:
            ends.append(i)
            room.append(free)
            free = 73
        free -= width + 1
    if rows:
        ends.append(len(rows))
        room.append(free)
    return ends, room


def _carry(rows, ends, room, j):
    """Correct old line slack by the signed width moved at the previous break."""
    n = len(rows)
    shift = 0
    previous = ends[j - 1] if j else 0
    while j < len(ends):
        original = end = ends[j]
        before = free = room[j] + shift
        if free < 0:
            while free < 0:
                end -= 1
                free += rows[end] + 1
        else:
            while end < n and free > rows[end]:
                free -= rows[end] + 1
                end += 1
        if end == original:
            room[j] = free
            return
        if end == previous:
            ends.insert(j, end)
            room.insert(j, free)
            return
        if j + 1 < len(ends) and end == ends[j + 1]:
            ends.pop(j)
            room.pop(j)
            room[j] = free
            return
        ends[j], room[j] = end, free
        previous = original
        j += 1
        if end == n:
            del room[j:]
            del ends[j:]
            return
        shift = before - free
    # The new paragraph may need additional lines.
    while end < n:
        free = 73
        while end < n and free > rows[end]:
            free -= rows[end] + 1
            end += 1
        ends.append(end)
        room.append(free)


def _breaks(initial, batches):
    rows = list(initial)
    n = len(rows)
    ends, room = _layout(rows)
    report = tuple(ends)
    history = [report]
    # Bound the number of independent cascades before rebuilding once.
    limit = max(2, min(8, n // 16))
    for batch in batches:
        if len(batch) > limit:
            for i, width in batch:
                rows[i] = width
            ends, room = _layout(rows)
            report = tuple(ends)
        else:
            changed = False
            for i, width in batch:
                if i < 0:
                    i += n
                old = rows[i]
                if width == old:
                    continue
                rows[i] = width
                j = bisect_right(ends, i)
                room[j] += old - width
                if old < width:
                    if room[j] >= 0:
                        continue
                elif j and ends[j - 1] == i and room[j - 1] > width:
                    j -= 1
                elif ends[j] == n or room[j] <= rows[ends[j]]:
                    continue
                _carry(rows, ends, room, j)
                changed = True
            if changed:
                report = tuple(ends)
        history.append(report)
    return tuple(history)


def _priorities(initial, batches):
    n = len(initial)
    scores = [value * n + i for i, value in enumerate(initial)]
    key = scores.__getitem__
    order = sorted(range(n), key=key)
    history = [tuple(order)]
    # A binary search is cheap, but a list move may shift the whole order.
    limit = max(1, min(32, n // 16))
    for batch in batches:
        if not batch:
            history.append(history[-1])
            continue
        if len(batch) > limit:
            for i, value in batch:
                scores[i] = value * n + (i if i >= 0 else n + i)
            order.sort(key=key)
        else:
            moved = False
            for i, value in batch:
                if i < 0:
                    i += n
                old = scores[i]
                new = value * n + i
                if old == new:
                    continue
                p = bisect_left(order, old, key=key)
                if new < old:
                    q = bisect_left(order, new, 0, p, key=key)
                else:
                    q = bisect_left(order, new, p + 1, n, key=key) - 1
                scores[i] = new
                if p != q:
                    order.insert(q, order.pop(p))
                    moved = True
            if not moved:
                history.append(history[-1])
                continue
        history.append(tuple(order))
    return tuple(history)


def competitor(payload):
    """Return the initial immutable answer followed by every committed revision."""
    kind, rows, batches = payload
    if kind == "profile":
        return _profiles(rows, batches)
    if kind == "travel":
        return _routes(rows, batches)
    if kind == "wrap":
        return _breaks(rows, batches)
    if kind == "rank":
        return _priorities(rows, batches)
    raise ValueError(kind)
