"""Exact load durations with local interval folding and a boundary sweep."""

from sys import hash_info


def _single(horizon, a, b, weight):
    span = b - a
    if not weight or not span:
        return ((0, horizon),)
    if span == horizon:
        return ((weight, span),)
    idle = (0, horizon - span)
    busy = (weight, span)
    return (idle, busy) if weight > 0 else (busy, idle)


def _ordered(horizon, events):
    """Use comparisons alone when integer hashes can wrap within the input."""
    points = [(horizon, 0)]
    for a, b, weight in events:
        if weight and a < b:
            points.append((a, weight))
            points.append((b, -weight))
    points.sort()
    spans = []
    previous = load = 0
    for t, change in points:
        if previous < t:
            spans.append((load, t - previous))
            previous = t
        load += change
    del points
    spans.sort()
    result = []
    ordered_spans = iter(spans)
    current, length = next(ordered_spans)
    for level, span in ordered_spans:
        if level == current:
            length += span
        else:
            result.append((current, length))
            current, length = level, span
    result.append((current, length))
    return tuple(result)


def solve(horizon, events):
    """Return (load, duration) pairs in increasing load order."""
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        return _single(horizon, *events[0])
    if horizon >= hash_info.modulus or n * 1_000_000 >= hash_info.modulus:
        return _ordered(horizon, events)

    durations = {}
    recorded = durations.get
    previous = 0
    if horizon <= 2 * n:
        # One array entry per possible boundary costs at most 2n + 1 slots.
        delta = [0] * (horizon + 1)
        for a, b, weight in events:
            if weight and a < b:
                delta[a] += weight
                delta[b] -= weight
        load = delta[0]
        delta[0] = 0
        delta[horizon] = 1  # Flush the final span regardless of the last change.
        for t, change in enumerate(delta):
            if change:
                durations[load] = recorded(load, 0) + (t - previous)
                previous = t
                load += change
        del delta
    else:
        # A run of equal pairs costs one pair of table updates, or none
        # when its signed contributions cancel.
        changes = {}
        lookup = changes.get
        left = right = -1
        pending = 0
        for a, b, weight in events:
            if a == left and b == right:
                pending += weight
            elif a == right and weight == pending:
                # The two signed changes at the shared boundary cancel.
                right = b
            elif weight and a < b:
                if pending:
                    changes[left] = lookup(left, 0) + pending
                    changes[right] = lookup(right, 0) - pending
                left, right, pending = a, b, weight
        if not changes:
            return _single(horizon, left, right, pending)
        if pending:
            changes[left] = lookup(left, 0) + pending
            changes[right] = lookup(right, 0) - pending
        load = changes.pop(0, 0)
        changes[horizon] = 1
        times = [t for t, change in changes.items() if change]
        times.sort()
        for t in times:
            durations[load] = recorded(load, 0) + (t - previous)
            previous = t
            load += changes[t]
        del changes, lookup, times
    return tuple(sorted(durations.items()))
