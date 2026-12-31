"""Exact signed load durations with separate handling for isolated windows."""

from itertools import repeat
from operator import itemgetter

# Only load keys use hashing. Cap every table even if all hashes collide.
_LIMIT = 512


def _one(horizon, width, load):
    if not width or not load:
        return ((0, horizon),)
    if width == horizon:
        return ((load, width),)
    idle = (0, horizon - width)
    used = (load, width)
    return (used, idle) if load < 0 else (idle, used)


def _finish(horizon, totals, chunks):
    # Only nonzero loads have been recorded. The complement includes both
    # uncovered gaps and periods of exact cancellation.
    if not chunks:
        idle = horizon - sum(totals.values())
        if idle:
            totals[0] = idle
        return tuple(sorted(totals.items()))

    chunks.extend(totals.items())
    idle = horizon - sum(map(itemgetter(1), chunks))
    if idle:
        chunks.append((0, idle))
    chunks.sort(key=itemgetter(0))
    stream = iter(chunks)
    previous, duration = next(stream)
    answer = []
    for load, width in stream:
        if load == previous:
            duration += width
        else:
            answer.append((previous, duration))
            previous, duration = load, width
    answer.append((previous, duration))
    return tuple(answer)


def _dense(events, low, high):
    deltas = [0] * (high - low + 1)
    for a, b, load in events:
        deltas[a - low] += load
        deltas[b - low] -= load
    return zip(range(low, high + 1), repeat(0), deltas)


def _sparse(horizon, events, totals, chunks):
    by_start = itemgetter(0)
    ordered = sorted(events, key=by_start)
    ordered.append((horizon, horizon, 0))
    ends = []
    right = 0
    for i, event in enumerate(ordered):
        a, b, load = event
        if a == b or not load:
            continue
        if right <= a and b <= ordered[i + 1][0]:
            # No earlier active window reaches a, and no later one
            # starts before b. The load is constant throughout [a,b).
            totals[load] = totals.get(load, 0) + (b - a)
            if len(totals) == _LIMIT:
                chunks.extend(totals.items())
                totals.clear()
        else:
            # Keep the original triple as its own start record. This
            # always writes at or behind i, preserving the lookahead.
            ordered[len(ends)] = event
            ends.append((b, 0, -load))
            if b > right:
                right = b
    # The starts are already an ordered run for the native list sort.
    if not ends:
        return ()
    del ordered[len(ends):]
    ordered.extend(ends)
    del ends
    ordered.sort(key=by_start)
    return ordered


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    start, stop, weight = events[0]
    if n == 1:
        return _one(horizon, stop - start, weight)
    last_start, last_stop, _ = events[-1]
    if start == last_start and stop == last_stop:
        net = 0
        for a, b, load in events:
            if a != start or b != stop:
                break
            net += load
        else:
            return _one(horizon, stop - start, net)

    totals, chunks = {}, []
    # Already ordered disjoint input requires no endpoint records in
    # either direction. Reject the whole attempt on a late inversion.
    if stop <= last_start or last_stop <= start:
        stream = events if stop <= last_start else reversed(events)
        end = 0
        for a, b, load in stream:
            if not load or a == b:
                continue
            if a < end:
                break
            totals[load] = totals.get(load, 0) + (b - a)
            if len(totals) == _LIMIT:
                chunks.extend(totals.items())
                totals.clear()
            end = b
        else:
            return _finish(horizon, totals, chunks)
        totals.clear()
        chunks.clear()

    # Use a dense difference table only for spans of at most 2n ticks.
    # Checking the first and last windows can rule it out without a scan.
    low, high = 0, horizon
    limit = 2 * n
    if horizon > limit and max(stop, last_stop) - min(start, last_start) <= limit:
        low = min(events, key=itemgetter(0))[0]
        high = max(events, key=itemgetter(1))[1]
    if high - low <= limit:
        changes = _dense(events, low, high)
    else:
        changes = _sparse(horizon, events, totals, chunks)

    level = previous = 0
    for time, _, delta in changes:
        if not delta:
            continue
        if level and time != previous:
            totals[level] = totals.get(level, 0) + (time - previous)
            if len(totals) == _LIMIT:
                chunks.extend(totals.items())
                totals.clear()
        previous = time
        level += delta
    return _finish(horizon, totals, chunks)
