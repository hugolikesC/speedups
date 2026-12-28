"""Demand-driven lookups specialized to the ordering required by each job."""

from bisect import bisect_left
from collections import defaultdict
from operator import itemgetter


def _dependencies(rows, roots):
    pending = list(roots)
    source = enumerate(rows)
    first = {}
    out = []
    # Iterating a growing list visits appended children in FIFO order.
    for name in pending:
        i = first.get(name)
        if i is None:
            for i, (other, _) in source:
                if other == name:
                    break
                first.setdefault(other, i)
            else:
                i = -1
        elif i == -1:
            continue
        # A consumed name can never be needed again, even if it was absent.
        first[name] = -1
        out.append((name, i))
        if i >= 0:
            pending.extend(rows[i][1])
    return tuple(out)


def _picking(rows, orders):
    # One projected key column. Searches for a given SKU never go backwards.
    n = len(rows)
    key = itemgetter(0)
    keys = list(map(key, rows[:64]))
    index = keys.index
    cursor = {}
    out = []
    for sku, demand in orders:
        i, left = cursor.get(sku, (-1, 0))
        picks = []
        while demand and i < n:
            if not left:
                start = i + 1
                while True:
                    try:
                        i = index(sku, start)
                        break
                    except ValueError:
                        start = len(keys)
                        if start == n:
                            i = n
                            break
                        keys.extend(map(key, rows[start:2*start]))
                if i == n:
                    break
                left = rows[i][1]
            if left >= demand:
                picks.append((i, demand))
                left -= demand
                demand = 0
            else:
                picks.append((i, left))
                demand -= left
                left = 0
        cursor[sku] = i, left
        out.append((tuple(picks), demand))
    return tuple(out)


def _transcript(rows, queries):
    source = enumerate(rows)
    positions = defaultdict(list)
    n = len(rows)
    out = []
    for start, words in queries:
        times = []
        for word in words:
            if start >= n:
                break
            hits = positions.get(word)
            if hits and hits[-1] >= start:
                i = hits[bisect_left(hits, start)]
            else:
                for i, (token, _) in source:
                    positions[token].append(i)
                    if i >= start and token == word:
                        break
                else:
                    break
            times.append(rows[i][1])
            start = i + 1
        else:
            out.append(tuple(times))
            continue
        out.append(())
    return tuple(out)


def competitor(payload):
    """Return the complete immutable answer stream for one table and job."""
    kind, rows, queries = payload
    if kind == 'dependencies':
        return _dependencies(rows, queries)
    if kind == 'picking':
        return _picking(rows, queries)
    if kind == 'transcript':
        return _transcript(rows, queries)
    raise ValueError('unknown job')
