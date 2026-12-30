"""Stable two-key ranking with sorted blocks."""
from bisect import bisect_left, bisect_right


def _prefix(keys, k, keep_ties):
    """Return ordered positions, optionally completing the last tied group."""
    n = len(keys)
    if k == 1:
        least = min(keys)
        if not keep_ties:
            return [keys.index(least)]
        return [i for i, value in enumerate(keys) if value == least]

    at = keys.__getitem__
    width = max(256, 4 * k)
    order = sorted(range(min(width, n)), key=at)
    for start in range(width, n, width):
        # Earlier equal keys win. Keep one extra position to detect a split tie.
        ceiling = keys[order[k]]
        del order[k + 1:]
        extra = [i for i in range(start, min(start + width, n))
                 if keys[i] < ceiling]
        if extra:
            order.extend(extra)
            order.sort(key=at)

    if keep_ties and k < n and keys[order[k - 1]] == keys[order[k]]:
        edge = keys[order[k]]
        if width < n:
            # Discarded equals can still win on the secondary key.
            del order[bisect_left(order, edge, key=at):]
            order.extend(i for i, value in enumerate(keys) if value == edge)
            return order
        k = bisect_right(order, edge, k + 1, key=at)
    del order[k:]
    return order


def _within(group, key, take):
    if take == 1:
        return (min(group, key=key),)
    if len(group) > max(256, 4 * take):
        order = _prefix(list(map(key, group)), take, False)
        return map(group.__getitem__, order)
    ordered = sorted(group, key=key)
    del ordered[take:]
    return ordered


def rank(rows, primary, secondary, limit=None):
    n = len(rows)
    k = n if limit is None else min(n, limit)
    if not k:
        return ()
    if n == 1:
        return rows
    if primary is secondary:
        return tuple(_within(rows, primary, k))

    keys = list(map(primary, rows))
    if keys[0] == keys[-1] and keys.count(keys[0]) == n:
        return tuple(_within(rows, secondary, k))

    order = _prefix(keys, k, True)
    result = list(map(rows.__getitem__, order))
    start, value = 0, keys[order[0]]
    for end, pos in enumerate(order):
        next_value = keys[pos]
        if next_value != value:
            if end - start > 1:
                group = result[start:end]
                group.sort(key=secondary)
                result[start:end] = group
            start, value = end, next_value

    # Only the final group can extend past the requested limit.
    if len(order) - start > 1:
        result[start:] = _within(result[start:], secondary, k - start)
    return tuple(result)
