"""Stable ranking by replacing groups of positions with their original rows."""


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    size = len(rows)
    if size < 2:
        return rows

    keep = size if limit is None else min(limit, size)
    keys = list(map(primary, rows))
    order = list(range(size))
    order.sort(key=keys.__getitem__)

    fetch = rows.__getitem__
    if primary is secondary:
        del order[keep:]
        return tuple(map(fetch, order))

    # The processed prefix contains rows. The untouched suffix contains indices.
    start = 0
    while start < keep:
        index = order[start]
        key = keys[index]
        end = start + 1
        # A row beyond the cutoff can still lead its group.
        while end < size and keys[order[end]] == key:
            end += 1
        if end == start + 1:
            order[start] = rows[index]
        else:
            order[start:end] = sorted(map(fetch, order[start:end]), key=secondary)
        start = end

    del order[keep:]
    return tuple(order)
