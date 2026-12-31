"""Exact signed occupancy histograms for a single batch of intervals."""

from operator import itemgetter


# Only small local histograms use hashing. Once full, freeze their subtotals
# and start over. Even a run of colliding keys has bounded table size.
_LIMIT = 512


def _finish(parts, totals):
    if not parts:
        return tuple(sorted(totals.items()))
    parts.extend(totals.items())
    parts.sort(key=itemgetter(0))
    entries = iter(parts)
    level, duration = next(entries)
    answer = []
    for other, length in entries:
        if other == level:
            duration += length
        else:
            answer.append((level, duration))
            level, duration = other, length
    answer.append((level, duration))
    return tuple(answer)


def _separate(horizon, events):
    # Ordered non-overlapping jobs already give the positive-length spans.
    end = 0
    idle = horizon
    totals = {}
    parts = []
    get = totals.get
    for a, b, weight in events:
        if not weight or a == b:
            continue
        if a < end:
            return None
        end = b
        length = b - a
        idle -= length
        old = get(weight, 0)
        totals[weight] = old + length
        if not old and len(totals) == _LIMIT:
            parts.extend(totals.items())
            totals.clear()
    if idle:
        totals[0] = idle
    return _finish(parts, totals)


def _dense(horizon, events):
    changes = [0] * (horizon + 1)
    for a, b, weight in events:
        changes[a] += weight
        changes[b] -= weight

    # No tick at the horizon is observed. Force a final boundary there.
    changes[-1] = 1
    level = last = 0
    totals = {}
    parts = []
    get = totals.get
    for when, change in enumerate(changes):
        if not change:
            continue
        if when:
            old = get(level, 0)
            totals[level] = old + (when - last)
            if not old and len(totals) == _LIMIT:
                parts.extend(totals.items())
                totals.clear()
        last = when
        level += change
    return _finish(parts, totals)


def _sparse(horizon, events):
    # A signed change biased by 2**20 lies in [48576, 2048576].
    # Keep starts and finishes in separate runs for nearly ordered inputs.
    bias = 1 << 20
    mask = (1 << 21) - 1
    points, ends = [], []
    for a, b, weight in events:
        if a != b and weight:
            points.append((a << 21) + (bias + weight))
            ends.append((b << 21) + (bias - weight))
    points.extend(ends)
    del ends
    points.sort()
    points.append((horizon << 21) + bias)

    level = last = 0
    totals = {}
    parts = []
    get = totals.get
    for point in points:
        when = point >> 21
        if when != last:
            old = get(level, 0)
            totals[level] = old + (when - last)
            if not old and len(totals) == _LIMIT:
                parts.extend(totals.items())
                totals.clear()
            last = when
        level += (point & mask) - bias
    return _finish(parts, totals)


def solve(horizon, events):
    """Return sorted (net load, duration) pairs for all occupied levels."""
    if horizon == 0:
        return ()
    if not events:
        return ((0, horizon),)
    answer = _separate(horizon, events)
    if answer is not None:
        return answer
    if horizon <= 2 * len(events):
        return _dense(horizon, events)
    return _sparse(horizon, events)
