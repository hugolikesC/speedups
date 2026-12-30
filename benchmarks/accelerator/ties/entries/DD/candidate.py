"""Stable ranking with one stored position per distinct primary key."""


def _prefix(items, count, key=None):
    if count == 1:
        return [min(items, key=key)]
    if 8 * count < len(items):
        from heapq import nsmallest
        return nsmallest(count, items, key=key)
    ordered = sorted(items, key=key)
    if count < len(ordered):
        del ordered[count:]
    return ordered


def rank(rows, primary, secondary, limit=None):
    n = len(rows)
    if limit is None or limit > n:
        limit = n
    if not limit:
        return ()
    if n == 1:
        return rows
    if primary is secondary:
        return tuple(_prefix(rows, limit, primary))

    first = {}
    ties = {}
    for i, value in enumerate(map(primary, rows)):
        start = first.setdefault(value, i)
        if start != i:
            group = ties.get(start)
            if group is None:
                ties[start] = [rows[start], rows[i]]
            else:
                group.append(rows[i])

    if len(first) == 1:
        group = ties[0]
        if limit < n:
            return tuple(_prefix(group, limit, secondary))
        group.sort(key=secondary)
        return tuple(group)

    # Each distinct primary contributes at least one row.
    leading = _prefix(first, limit)
    positions = map(first.__getitem__, leading)
    if not ties:
        return tuple(map(rows.__getitem__, positions))

    result = []
    for start in positions:
        group = ties.get(start)
        if group is None:
            result.append(rows[start])
        else:
            remaining = limit - len(result)
            if remaining < len(group):
                result.extend(_prefix(group, remaining, secondary))
                break
            group.sort(key=secondary)
            result.extend(group)
        if len(result) == limit:
            break
    return tuple(result)
