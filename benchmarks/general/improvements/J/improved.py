"""Repair the exposed parts of an ordered report after a committed batch."""

from bisect import bisect_left, bisect_right
from operator import itemgetter


def _prune(points):
    keep = []
    for point in points:
        x, y = point
        while len(keep) >= 2:
            a, u = keep[-2]
            b, v = keep[-1]
            if (v - u) * (x - b) > (y - v) * (b - a):
                break
            keep.pop()
        keep.append(point)
    return tuple(keep)


def _hull(rows, offset=0):
    """Records on both sides suffice, including both ends of a flat peak."""
    n = len(rows)
    if n < 3:
        return tuple(enumerate(rows, offset))
    peak = max(rows)
    high = rows[0]
    left = [(offset, high)]
    if high < peak:
        for i in range(1, n):
            if rows[i] > high:
                high = rows[i]
                left.append((i + offset, high))
                if high == peak:
                    break
    middle = left[-1][0] - offset
    if middle != n - 1:
        high = rows[-1]
        right = [(offset + n - 1, high)]
        if high < peak:
            for i in range(n - 2, middle, -1):
                if rows[i] > high:
                    high = rows[i]
                    right.append((i + offset, high))
                    if high == peak:
                        break
        left.extend(reversed(right))
    return _prune(left)


def _lift(hull, j, x, y):
    """Splice one point strictly above the old chain at lower bound j."""
    left = j - 1
    right = j + (hull[j][0] == x)
    while left > 0:
        a, u = hull[left - 1]
        b, v = hull[left]
        if (v - u) * (x - b) > (y - v) * (b - a):
            break
        left -= 1
    while right + 1 < len(hull):
        a, u = hull[right]
        b, v = hull[right + 1]
        if (u - y) * (b - a) > (v - u) * (a - x):
            break
        right += 1
    return hull[:left + 1] + ((x, y),) + hull[right:]


def _lower(rows, hull, drops):
    """The points still on the interim hull separate independent holes."""
    gaps = []
    for x in sorted(drops):
        j = bisect_left(hull, (x,))
        if hull[j][0] != x:
            continue
        if gaps and gaps[-1][1] + 1 == j:
            gaps[-1] = gaps[-1][0], j
        else:
            gaps.append((j, j))
    if not gaps:
        return hull
    out = []
    cursor = 0
    for first, last in gaps:
        lo = max(0, first - 1)
        hi = min(len(hull) - 1, last + 1)
        a, b = hull[lo][0], hull[hi][0]
        patch = _hull(rows[a:b + 1], a)
        # Neighboring holes can share one surviving endpoint.
        out.extend(hull[cursor:lo])
        out.extend(patch[1:] if cursor > lo else patch)
        cursor = hi + 1
    out.extend(hull[cursor:])
    return tuple(out)


def _profiles(initial, batches):
    rows = list(initial)
    n = len(rows)
    hull = _hull(rows)
    history = [hull]
    coord = itemgetter(0)
    xs = tuple(map(coord, hull))
    limit = max(2, n // (1 + n.bit_length()))
    for edits in batches:
        if len(edits) > limit:
            for i, height in edits:
                rows[i] = height
            hull = _hull(rows)
        else:
            # Only record possible failures here. A later alias may undo one.
            suspect = None
            for i, height in edits:
                if i < 0:
                    i += n
                old = rows[i]
                rows[i] = height
                if height == old:
                    continue
                j = bisect_left(xs, i)
                b, v = hull[j]
                if i != b:
                    if height < old:
                        continue
                    a, u = hull[j - 1]
                    if (height - u) * (b - a) <= (v - u) * (i - a):
                        continue
                if suspect is None:
                    suspect = {}
                suspect[i] = j
            if suspect is None:
                history.append(hull)
                continue
            lifts = {}
            drops = []
            for i, j in suspect.items():
                b, v = hull[j]
                y = rows[i]
                if i == b:
                    if y < v:
                        drops.append(i)
                    elif y > v:
                        lifts[i] = y
                else:
                    a, u = hull[j - 1]
                    if (y - u) * (b - a) > (v - u) * (i - a):
                        lifts[i] = y
            if len(lifts) == 1:
                x, y = lifts.popitem()
                hull = _lift(hull, suspect[x], x, y)
            elif lifts:
                points = dict(hull)
                points.update(lifts)
                hull = _prune(sorted(points.items()))
            if drops:
                hull = _lower(rows, hull, drops)
        xs = tuple(map(coord, hull))
        history.append(hull)
    return tuple(history)


def _distances(rows):
    """Add a stop, then repair the only two earlier labels it can lower."""
    n = len(rows)
    if n == 1:
        return [0]
    if n == 2:
        return [0, min(rows[1])]
    d = [0] * n
    first = rows[1][0]
    second = first + rows[2][0]
    for _ in range(3):
        d[1], d[2] = first, second
        for i in range(3, n):
            a, _, c = rows[i]
            prev = d[i - 1]
            local = prev + a
            express = d[i - 3] + c
            if local <= express:
                d[i] = local
                continue
            d[i] = express
            if express < prev:
                via = express + rows[i - 1][1]
                if via < prev:
                    d[i - 1] = via
                    via += rows[i - 2][1]
                    if via < d[i - 2]:
                        d[i - 2] = via
        # Add the exit by the final +1 edge, stopping at the first match.
        cost = 0
        for i in range(n - 1, 0, -1):
            cost += rows[i][1]
            if cost >= d[i]:
                break
            d[i] = cost
        x = rows[1][2] + d[n - 2]
        y = rows[2][2] + d[n - 1]
        if x >= d[1] and y >= d[2]:
            break
        first = min(rows[1][0], x)
        second = min(first + rows[2][0], y)
        first = min(first, second + rows[1][1])
    return d


def _routes(initial, batches):
    rows = list(initial)
    n = len(rows)
    d = _distances(rows)
    answer = tuple(d)
    history = [answer]
    limit = max(1, n // 16)
    for edits in batches:
        if len(edits) > n:
            for i, costs in edits:
                rows[i] = costs
            d = _distances(rows)
            answer = tuple(d)
            history.append(answer)
            continue
        pending = []
        for i, costs in edits:
            rows[i] = costs
            if i < 0:
                i += n
            if i:
                pending.append(i)
        writes = 0
        while pending:
            i = pending.pop()
            a, b, c = rows[i]
            x = a + d[i - 1]
            y = b + d[i + 1 - n]
            z = c + d[i - 3]
            best = min(x, y, z)
            # Each checked origin must have a tight step that decreases
            # the label or leads directly to zero. A cycle is insufficient.
            if not (a and b and c) and not (
                (x == best and (a or i == 1)) or
                (y == best and (b or i == n - 1)) or
                (z == best and (c or (i - 3) % n == 0))
            ):
                d = _distances(rows)
                writes = 1
                break
            if best != d[i]:
                if writes == limit:
                    d = _distances(rows)
                    break
                d[i] = best
                writes += 1
                # Exactly the three incoming edges may have lost their proof.
                if i != 1:
                    pending.append(i - 1)
                if i + 1 != n:
                    pending.append(i + 1)
                jump = (i + 3) % n
                if jump:
                    pending.append(jump)
        if writes:
            answer = tuple(d)
        history.append(answer)
    return tuple(history)


def _lines(rows):
    ends, slack = [], []
    free = 73
    for i, width in enumerate(rows):
        if width >= free:
            ends.append(i)
            slack.append(free)
            free = 73
        free -= width + 1
    if rows:
        ends.append(len(rows))
        slack.append(free)
    return ends, slack


def _repack(rows, ends, slack, suspects):
    """Consume entire old lines, splitting only the line at a new break."""
    n = len(rows)
    if len(suspects) > 1:
        suspects = sorted(set(suspects))
    single = len(suspects) == 1
    new_ends, new_slack = [], []
    cursor = 0
    for j in suspects:
        if j < cursor:
            continue
        if slack[j] >= 0 and (ends[j] == n or slack[j] <= rows[ends[j]]):
            continue
        if not single:
            new_ends.extend(ends[cursor:j])
            new_slack.extend(slack[cursor:j])
        pos = ends[j - 1] if j else 0
        remaining = 73 - slack[j]
        free = 73
        while True:
            if remaining <= free:
                free -= remaining
                pos = ends[j]
                j += 1
                if pos == n or rows[pos] >= free:
                    new_ends.append(pos)
                    new_slack.append(free)
                    cursor = j
                    break
                remaining = 73 - slack[j]
                continue
            # The old line straddles a new break. Work from either end.
            if free * 2 >= remaining:
                pos = ends[j]
                free -= remaining
                deficit = free
                while free < 0:
                    pos -= 1
                    free += rows[pos] + 1
                remaining = free - deficit
            else:
                before = free
                while rows[pos] < free:
                    free -= rows[pos] + 1
                    pos += 1
                remaining -= before - free
            new_ends.append(pos)
            new_slack.append(free)
            free = 73
    if not cursor:
        return None
    if single:
        ends[suspects[0]:cursor] = new_ends
        slack[suspects[0]:cursor] = new_slack
        return ends, slack
    new_ends.extend(ends[cursor:])
    new_slack.extend(slack[cursor:])
    return new_ends, new_slack


def _wrapping(initial, batches):
    rows = list(initial)
    n = len(rows)
    ends, slack = _lines(rows)
    answer = tuple(ends)
    history = [answer]
    limit = max(2, n // (1 + n.bit_length()))
    for edits in batches:
        if len(edits) > limit:
            for i, width in edits:
                rows[i] = width
            ends, slack = _lines(rows)
            answer = tuple(ends)
        else:
            suspects = None
            for i, width in edits:
                if i < 0:
                    i += n
                old = rows[i]
                if old == width:
                    continue
                rows[i] = width
                j = bisect_right(ends, i)
                slack[j] += old - width
                if width > old:
                    if slack[j] >= 0:
                        continue
                    if suspects is None:
                        suspects = []
                    suspects.append(j)
                    continue
                if ends[j] < n and slack[j] > rows[ends[j]]:
                    if suspects is None:
                        suspects = []
                    suspects.append(j)
                if j and ends[j - 1] == i and slack[j - 1] > width:
                    if suspects is None:
                        suspects = []
                    suspects.append(j - 1)
            if suspects is not None:
                updated = _repack(rows, ends, slack, suspects)
                if updated is not None:
                    ends, slack = updated
                    answer = tuple(ends)
        history.append(answer)
    return tuple(history)


def _splice_order(order, scores, edits):
    """Schedule insertions and deletions against one frozen permutation."""
    n = len(order)
    changes = {}
    for i, value in edits:
        if i < 0:
            i += n
        changes[i] = value * n + i
    events = []
    key = scores.__getitem__
    for i, new in changes.items():
        old = scores[i]
        if old == new:
            continue
        p = bisect_left(order, old, key=key)
        if old < new:
            q = bisect_left(order, new, p + 1, n, key=key)
        else:
            q = bisect_left(order, new, 0, p, key=key)
        events.append((p, 1))
        events.append((q, 0, new, i))
    if not events:
        return order
    for i, new in changes.items():
        scores[i] = new
    # Every possibly broken adjacency touches one of the removed positions.
    for event in events[::2]:
        p = event[0]
        value = scores[order[p]]
        if ((p and scores[order[p - 1]] > value) or
                (p + 1 < n and scores[order[p + 1]] < value)):
            break
    else:
        return order
    events.sort()
    out = []
    cursor = 0
    for event in events:
        cut = event[0]
        if cursor < cut:
            out.extend(order[cursor:cut])
        if event[1]:
            cursor = cut + 1
        else:
            out.append(event[3])
            cursor = cut
    out.extend(order[cursor:])
    return out


def _ranks(initial, batches):
    n = len(initial)
    scores = [v * n + i for i, v in enumerate(initial)]
    key = scores.__getitem__
    order = sorted(range(n), key=key)
    answer = tuple(order)
    history = [answer]
    limit = max(4, n // (1 + n.bit_length()))
    for edits in batches:
        if len(edits) <= 4:
            moved = False
            for i, value in edits:
                if i < 0:
                    i += n
                old = scores[i]
                new = value * n + i
                if old == new:
                    continue
                p = bisect_left(order, old, key=key)
                if new > old:
                    if p + 1 == n or scores[order[p + 1]] > new:
                        scores[i] = new
                        continue
                    q = bisect_left(order, new, p + 2, n, key=key) - 1
                else:
                    if not p or scores[order[p - 1]] < new:
                        scores[i] = new
                        continue
                    q = bisect_left(order, new, 0, p - 1, key=key)
                scores[i] = new
                # Near the start, a local rotation can spare a long tail.
                if p < q and n - q > 8 * (q - p):
                    order[p:q] = order[p + 1:q + 1]
                    order[q] = i
                elif p > q and n - p > 8 * (p - q):
                    order[q + 1:p + 1] = order[q:p]
                    order[q] = i
                else:
                    order.insert(q, order.pop(p))
                moved = True
            if moved:
                answer = tuple(order)
        elif len(edits) <= limit:
            updated = _splice_order(order, scores, edits)
            if updated is not order:
                order = updated
                answer = tuple(order)
        else:
            for i, value in edits:
                scores[i] = value * n + (i if i >= 0 else n + i)
            order.sort(key=key)
            answer = tuple(order)
        history.append(answer)
    return tuple(history)


def improved(payload):
    """Return the immutable initial report followed by one per batch."""
    kind, initial, batches = payload
    if kind == "profile":
        return _profiles(initial, batches)
    if kind == "travel":
        return _routes(initial, batches)
    if kind == "wrap":
        return _wrapping(initial, batches)
    if kind == "rank":
        return _ranks(initial, batches)
    raise ValueError(kind)
