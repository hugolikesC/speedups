"""Exact load durations for one batch of half-open intervals."""


def _first(pair):
    return pair[0]


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        a, b, weight = events[0]
        if a == b or not weight:
            return ((0, horizon),)
        duration = b - a
        if duration == horizon:
            return ((weight, duration),)
        idle = (0, horizon - duration)
        busy = (weight, duration)
        return (idle, busy) if weight > 0 else (busy, idle)

    level = 0
    if horizon <= 3 * n:
        # A compact timestamp domain permits counting sort of changes.
        changes = [0] * (horizon + 1)
        for a, b, weight in events:
            changes[a] += weight
            changes[b] -= weight
        # Flush the final interval even if all changes there cancel.
        # The load after the horizon is never observed.
        changes[horizon] = 1
        boundaries = enumerate(changes)
        del changes
    else:
        boundaries = []
        add = boundaries.append
        for a, b, weight in events:
            if not weight or a == b:
                continue
            # Fold changes at the two known edges into the initial
            # load and the final flush. Only interior times need sorting.
            if a:
                add((a, weight))
            else:
                level += weight
            if b < horizon:
                add((b, -weight))
        if not boundaries:
            return ((level, horizon),)
        boundaries.sort(key=_first)
        add((horizon, 1))
        del add
        n = len(boundaries) // 2

    # Distinct levels in any window of 'width' consecutive integers
    # occupy distinct slots, even when the window straddles zero.
    width = 2 * min(n, horizon, 32760) + 1
    keys = [None] * width
    totals = [0] * width
    used = []
    overflow = []
    previous = 0
    for time, change in boundaries:
        if not change:
            continue
        if time != previous:
            span = time - previous
            slot = level % width
            key = keys[slot]
            if key == level:
                totals[slot] += span
            elif key is None:
                keys[slot] = level
                totals[slot] = span
                used.append(slot)
            else:
                overflow.append((level, span))
            previous = time
        level += change
    del boundaries

    rows = [(keys[i], totals[i]) for i in used]
    if overflow:
        # Slots never change owners. No spilled key is present in rows.
        overflow.sort(key=_first)
        pairs = iter(overflow)
        last, total = next(pairs)
        for key, span in pairs:
            if key == last:
                total += span
            else:
                rows.append((last, total))
                last, total = key, span
        rows.append((last, total))
    rows.sort()
    return tuple(rows)
