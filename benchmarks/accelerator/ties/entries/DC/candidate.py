"""Stable two-key ranking with a moving primary cutoff for short prefixes."""
from bisect import bisect_left
from heapq import nsmallest
from itertools import chain, islice


def _insert(keys, groups, value, row):
    index = bisect_left(keys, value)
    if index < len(keys) and keys[index] == value:
        groups[index].append(row)
    else:
        keys.insert(index, value)
        groups.insert(index, [row])


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if len(rows) == 1:
        return rows
    if limit is None or limit > 64 or limit * 4 > len(rows):
        ordered = sorted(rows, key=secondary)
        if primary is not secondary:
            ordered.sort(key=primary)
        if limit is not None and limit < len(rows):
            del ordered[limit:]
        return tuple(ordered)

    source = iter(rows)
    keys, groups = [], []
    for row in islice(source, limit):
        _insert(keys, groups, primary(row), row)

    cutoff, boundary = keys[-1], groups[-1]
    # need counts prefix slots left after all strictly smaller groups.
    need = len(boundary)
    for row in source:
        value = primary(row)
        if value > cutoff:
            continue
        if value == cutoff:
            boundary.append(row)
            continue
        _insert(keys, groups, value, row)
        need -= 1
        if need == 0:
            # Exactly limit rows remain, so the next group fits in full.
            keys.pop()
            groups.pop()
            cutoff, boundary = keys[-1], groups[-1]
            need = len(boundary)

    if primary is secondary:
        del boundary[need:]
    else:
        for group in groups[:-1]:
            if len(group) > 1:
                group.sort(key=secondary)
        if len(boundary) > need:
            groups[-1] = nsmallest(need, boundary, key=secondary)
        elif need > 1:
            boundary.sort(key=secondary)
    return tuple(chain.from_iterable(groups))
