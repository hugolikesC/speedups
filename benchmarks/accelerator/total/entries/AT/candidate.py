"""Find recurrence with sparse samples, then fill and gather ordered tables."""


def _index(keys):
    n = len(keys)
    if n >= 64:
        # Consecutive strides avoid following one column of a regular grid.
        # Gaps are at most w and the first w positions are all present.
        w = int(n ** 0.5)
        mid = n // 2
        sample = keys[:w] + keys[w:mid:w] + keys[mid:-w:w - 1] + keys[-w:]
        if len(set(sample)) == len(sample):
            return None
    table = dict.fromkeys(keys)
    return table if len(table) < n else None


def run(prepare, finish, items):
    n = len(items)
    if n < 8:
        return tuple(map(finish, map(prepare, items)))

    first = items[0]
    if first == items[-1] and items.count(first) == n:
        return (finish(prepare(first)),) * n

    raw = _index(items)
    keys = tuple(map(prepare, items if raw is None else raw))
    first = keys[0]
    if first == keys[-1] and keys.count(first) == len(keys):
        return (finish(first),) * n

    middle = _index(keys)
    if raw is None and middle is None:
        return tuple(map(finish, keys))

    from operator import itemgetter
    if middle is None:
        raw.update(zip(raw, map(finish, keys)))
    else:
        # Replacing existing values leaves both key iterators in the same order.
        middle.update(zip(middle, map(finish, middle)))
        if raw is None:
            return itemgetter(*keys)(middle)
        # Stream the resolved values straight into the outer index.
        raw.update(zip(raw, map(middle.__getitem__, keys)))

    del keys, middle
    return itemgetter(*items)(raw)
