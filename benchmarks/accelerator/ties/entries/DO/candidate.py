"""Stable two-key ranking with a scan for adjacent primary ties."""

from bisect import bisect_right
from itertools import compress, islice, repeat
from operator import eq, gt, lt


def _by_one(rows, key, k):
    if k == 1:
        return (min(rows, key=key),)
    out = sorted(rows, key=key)
    del out[k:]
    return tuple(out)


def _refine(out, start, stop, secondary):
    if stop == start + 2:
        a, b = out[start], out[start + 1]
        if secondary(a) > secondary(b):
            out[start], out[start + 1] = b, a
    else:
        group = out[start:stop]
        group.sort(key=secondary)
        out[start:stop] = group


def rank(rows, primary, secondary, limit=None):
    n = len(rows)
    if limit == 0 or n < 2:
        return rows[:limit]
    k = n if limit is None else min(n, limit)
    if primary is secondary:
        return _by_one(rows, primary, k)

    keys = list(map(primary, rows))
    if k == 1:
        low = min(keys)
        if keys.count(low) == 1:
            return (rows[keys.index(low)],)
        tied = compress(rows, map(eq, keys, repeat(low)))
        return (min(tied, key=secondary),)

    if keys[0] == keys[-1]:
        if keys.count(keys[0]) == n:
            del keys
            return _by_one(rows, secondary, k)
    else:
        # Strict order rules out ties. Reversal is safe only in that case.
        forward = keys[0] < keys[-1]
        if all(map(lt if forward else gt, keys, islice(keys, 1, None))):
            return rows[:k] if forward else rows[n - k:][::-1]

    order = sorted(range(n), key=keys.__getitem__)
    if k < n:
        stop = k
        if keys[order[k - 1]] == keys[order[k]]:
            stop = bisect_right(order, keys[order[k]], k + 1, key=keys.__getitem__)
        del order[stop:]

    # A match at j joins positions j - 1 and j. Only matches enter the loop.
    keys = list(map(keys.__getitem__, order))
    matches = compress(range(1, len(keys)), map(eq, keys, islice(keys, 1, None)))
    del keys
    first = next(matches, None)
    selected = map(rows.__getitem__, order)
    if first is None:
        return tuple(selected)

    out = list(selected)
    del order
    start, stop = first - 1, first + 1
    for j in matches:
        if j != stop:
            _refine(out, start, stop, secondary)
            start = j - 1
        stop = j + 1
    if start + 1 == k:
        out[start] = min(out[start:stop], key=secondary)
    else:
        _refine(out, start, stop, secondary)
    del out[k:]
    return tuple(out)
