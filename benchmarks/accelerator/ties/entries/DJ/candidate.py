"""Stable ranking with a direct lookup for distinct primary keys."""


def _winner(rows, primary, secondary):
    it = iter(rows)
    best = next(it)
    low = primary(best)
    tie = None
    for row in it:
        key = primary(row)
        if key < low:
            best, low, tie = row, key, None
        elif key == low:
            if tie is None:
                tie = secondary(best)
            other = secondary(row)
            if other < tie:
                best, tie = row, other
    return (best,)


def _single_key(rows, key, limit):
    if limit == 1:
        return (min(rows, key=key),)
    result = sorted(rows, key=key)
    if limit is not None:
        del result[limit:]
    return tuple(result)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return rows
    if primary is secondary:
        return _single_key(rows, primary, limit)
    if n == 2:
        left, right = rows
        a, b = primary(left), primary(right)
        if b < a or (a == b and secondary(right) < secondary(left)):
            rows = (right, left)
        return rows[:limit]
    if limit == 1:
        return _winner(rows, primary, secondary)

    first = list(map(primary, rows))
    lookup = dict(zip(first, rows))
    distinct = len(lookup)
    if distinct == n:
        del first
        order = sorted(lookup)
        if limit is not None:
            del order[limit:]
        return tuple(map(lookup.__getitem__, order))

    # The lookup lost occurrences. The per-position keys still have them all.
    del lookup
    if distinct == 1:
        del first
        return _single_key(rows, secondary, limit)

    second = list(map(secondary, rows))
    order = sorted(range(n), key=second.__getitem__)
    del second
    order.sort(key=first.__getitem__)
    if limit is not None:
        del order[limit:]
    return tuple(map(rows.__getitem__, order))
