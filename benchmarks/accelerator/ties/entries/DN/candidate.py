"""Stable ranking with separate key lifetimes and a bounded small prefix."""


class _WorstFirst(tuple):
    __slots__ = ()
    __lt__ = tuple.__gt__
    __gt__ = tuple.__lt__


def _first(rows, primary, secondary):
    source = iter(rows)
    best = next(source)
    low = primary(best)
    tie = None
    for row in source:
        key = primary(row)
        if key < low:
            best, low, tie = row, key, None
        elif key == low and primary is not secondary:
            if tie is None:
                tie = secondary(best)
            other = secondary(row)
            if other < tie:
                best, tie = row, other
    return (best,)


def _prefix(rows, primary, secondary, k):
    from heapq import heapify, heapreplace

    same = primary is secondary
    keys = map(primary, rows)
    heap = []
    for i in range(k):
        a = next(keys)
        b = 0 if same else secondary(rows[i])
        heap.append(_WorstFirst((a, b, i)))
    heapify(heap)
    high, tie, _ = heap[0]

    for i, a in enumerate(keys, k):
        if a > high:
            continue
        b = 0 if same else secondary(rows[i])
        # An equal pair always arrives later than the current boundary.
        if a < high or b < tie:
            heapreplace(heap, _WorstFirst((a, b, i)))
            high, tie, _ = heap[0]

    heap.sort(reverse=True)
    return tuple(rows[entry[2]] for entry in heap)


def rank(rows, primary, secondary, limit=None):
    n = len(rows)
    if limit == 0:
        return ()
    if n < 2:
        return rows
    if limit == 1:
        return _first(rows, primary, secondary)
    if limit is not None and limit <= n // 8:
        return _prefix(rows, primary, secondary, limit)

    ordered = list(rows)
    if primary is not secondary:
        ordered.sort(key=secondary)
    ordered.sort(key=primary)
    if limit is not None and limit < n:
        del ordered[limit:]
    return tuple(ordered)
