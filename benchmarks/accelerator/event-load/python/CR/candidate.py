"""Measure signed loads on one timeline without expanding long intervals."""

from operator import itemgetter
from sys import hash_info


# Keep both dictionaries bounded, including on platforms where many valid
# times can have identical integer hashes. The cap changes only the work.
_LIMIT = 4096 if hash_info.modulus > 10**15 else 64


def _one(horizon, length, load):
    if not load or not length:
        return ((0, horizon),)
    if length == horizon:
        return ((load, length),)
    idle = (0, horizon - length)
    busy = (load, length)
    return (busy, idle) if load < 0 else (idle, busy)


def _two(horizon, first, second):
    a, b, x = first
    c, d, y = second
    if not x or a == b:
        return _one(horizon, d - c, y)
    if not y or c == d:
        return _one(horizon, b - a, x)
    both = min(b, d) - max(a, c)
    if both < 0:
        both = 0
    left, right = b - a - both, d - c - both
    idle = horizon - left - right - both
    totals = {}
    if idle:
        totals[0] = idle
    if left:
        totals[x] = left
    if right:
        totals[y] = totals.get(y, 0) + right
    if both:
        totals[x + y] = totals.get(x + y, 0) + both
    return tuple(sorted(totals.items()))


def _finish(totals, parts):
    if not parts:
        return tuple(sorted(totals.items()))
    # Merge equal levels from separate bounded maps. Compact in place,
    # retaining the original pair whenever its level occurs only once.
    parts.extend(totals.items())
    parts.sort(key=itemgetter(0))
    used = 0
    last = None
    for pair in parts:
        if pair[0] == last:
            parts[used - 1] = (last, parts[used - 1][1] + pair[1])
        else:
            parts[used] = pair
            last = pair[0]
            used += 1
    del parts[used:]
    return tuple(parts)


def _disjoint(horizon, events):
    """Try a direct tally, abandoning it on the first ordering violation."""
    totals = {}
    parts = []
    get = totals.get
    idle = horizon
    prev = 0
    for a, b, w in events:
        if not w or a == b:
            continue
        if a < prev:
            return None
        span = b - a
        idle -= span
        totals[w] = get(w, 0) + span
        if len(totals) == _LIMIT:
            parts.extend(totals.items())
            totals.clear()
        prev = b
    if idle:
        totals[0] = idle
    return _finish(totals, parts)


def _sweep(horizon, markers):
    """A marker holds time in its first field and change in its last."""
    totals = {}
    parts = []
    get = totals.get
    level = prev = 0
    for marker in markers:
        change = marker[-1]
        if not change:
            continue
        now = marker[0]
        if now != prev:
            totals[level] = get(level, 0) + (now - prev)
            if len(totals) == _LIMIT:
                parts.extend(totals.items())
                totals.clear()
            prev = now
        level += change
    if prev < horizon:
        totals[level] = get(level, 0) + (horizon - prev)
    return _finish(totals, parts)


def _sparse(horizon, events):
    changes = {}
    get = changes.get
    if len(events) <= _LIMIT // 2:
        for a, b, w in events:
            if w and a != b:
                changes[a] = get(a, 0) + w
                changes[b] = get(b, 0) - w
    else:
        for i, (a, b, w) in enumerate(events):
            if not w or a == b:
                continue
            changes[a] = get(a, 0) + w
            changes[b] = get(b, 0) - w
            if len(changes) >= _LIMIT:
                # The prefix is already coalesced. Each remaining event
                # is its own start marker. Only its end needs a new pair.
                tail = events[i + 1:]
                markers = [(end, -load) for _, end, load in tail]
                markers.extend(tail)
                markers.extend(changes.items())
                del tail
                markers.sort(key=itemgetter(0))
                return _sweep(horizon, markers)

    # Here the number of possible output levels is also bounded by the
    # number of distinct endpoints plus one. Use the final time as a sentinel.
    level = changes.pop(0, 0)
    changes[horizon] = 0
    totals = {}
    get = totals.get
    prev = 0
    for now in sorted(changes):
        totals[level] = get(level, 0) + (now - prev)
        level += changes[now]
        prev = now
    return tuple(sorted(totals.items()))


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    first = events[0]
    a, b, w = first
    if n == 1:
        return _one(horizon, b - a, w)
    if n == 2:
        return _two(horizon, first, events[1])

    last = events[-1]
    if a == last[0] and b == last[1]:
        middle = events[n // 2]
        if first == last == middle and events.count(first) == n:
            return _one(horizon, b - a, w * n)
        if a == middle[0] and b == middle[1]:
            net = 0
            for start, end, load in events:
                if start != a or end != b:
                    break
                net += load
            else:
                return _one(horizon, b - a, net)
    if b <= events[1][0] and events[-2][1] <= last[0]:
        result = _disjoint(horizon, events)
        if result is not None:
            return result
    elif last[1] <= events[-2][0] and events[1][1] <= a:
        result = _disjoint(horizon, reversed(events))
        if result is not None:
            return result

    # A dense difference table is allowed only within twice the event
    # count. On a far-away cluster, first verify its entire extent.
    width = n * 2
    if horizon <= width:
        changes = [0] * (horizon + 1)
        for start, end, load in events:
            changes[start] += load
            changes[end] -= load
        return _sweep(horizon, enumerate(changes))
    if (n >= 32 and b - a <= width and abs(last[0] - a) <= width
            and abs(events[n // 2][0] - a) <= width):
        low = min(events)[0]
        high = max(events, key=itemgetter(1))[1]
        if high - low <= width:
            changes = [0] * (high - low + 1)
            for start, end, load in events:
                changes[start - low] += load
                changes[end - low] -= load
            return _sweep(horizon, enumerate(changes, low))

    return _sparse(horizon, events)
