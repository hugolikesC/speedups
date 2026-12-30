"""Fixed controls for stable two-key sorting. See PLAN.md."""
from heapq import nsmallest


def _take(ordered, limit):
    if limit is not None and limit < len(ordered):
        ordered = ordered[:limit]
    return tuple(ordered)


def pairs(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    ordered = sorted(rows, key=lambda row: (primary(row), secondary(row)))
    return _take(ordered, limit)


def passes(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    ordered = sorted(rows, key=secondary)
    ordered.sort(key=primary)
    return _take(ordered, limit)


def heap(rows, primary, secondary, limit=None):
    if limit is None or limit >= len(rows):
        return pairs(rows, primary, secondary, limit)
    if limit == 0:
        return ()
    return tuple(nsmallest(limit, rows, key=lambda row: (primary(row), secondary(row))))


def _emit(result, block, secondary, need):
    if len(block) == 1:
        result.append(block[0])
    elif need == 1:
        result.append(min(block, key=secondary))
    else:
        block.sort(key=secondary)
        if need < len(block):
            del block[need:]
        result.extend(block)


def buckets(rows, primary, secondary, limit=None):
    if limit == 0 or len(rows) < 2:
        return rows[:limit]
    bound = len(rows) if limit is None else limit
    groups = {}
    for row in rows:
        groups.setdefault(primary(row), []).append(row)
    result = []
    for k in sorted(groups):
        _emit(result, groups[k], secondary, bound - len(result))
        if len(result) >= bound:
            break
    return tuple(result)


def runs(rows, primary, secondary, limit=None):
    n = len(rows)
    if limit == 0 or n < 2:
        return rows[:limit]
    bound = n if limit is None else min(n, limit)
    keys = list(map(primary, rows))
    order = sorted(range(n), key=keys.__getitem__)
    result = []
    start = 0
    while start < bound:
        val = keys[order[start]]
        end = start + 1
        while end < n and keys[order[end]] == val:
            end += 1
        if end == start + 1:
            result.append(rows[order[start]])
        else:
            group = [rows[i] for i in order[start:end]]
            _emit(result, group, secondary, bound - start)
        start = end
    return tuple(result)


CONTROLS = dict(Pairs=pairs, Passes=passes, Heap=heap, Buckets=buckets, Runs=runs)
