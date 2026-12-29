"""Expand small observed key sets at either stage of a total map."""


def _probe(values):
    # Adjacent keys expose runs. Spaced keys also see beyond a unique prefix.
    n = len(values)
    if n <= 128:
        sample = values
    else:
        stride = (n + 127) // 128
        sample = values[:16] + values[16::stride]
    keys = dict.fromkeys(sample)
    if len(keys) + 2 > len(sample):
        return None
    # With many different sample keys a lookup is likely to miss. Discover
    # the rest before computing anything, and drop a nearly unique table.
    if len(keys) * 4 > len(sample):
        if len(sample) < n:
            keys = dict.fromkeys(values)
        if len(keys) * 8 > n * 7:
            return None
    return keys


def _expand(values, table, solve):
    if len(table) == 1 and values.count(values[0]) == len(values):
        return tuple(solve(table)) * len(values)

    # Only existing values change, so both key iterators keep the same order.
    table.update(zip(table, solve(table)))
    try:
        # Only dictionary retrieval runs here. A hit needs just one lookup.
        return tuple(map(table.__getitem__, values))
    except KeyError:
        pass

    # The first lookup pass was incomplete. Preserve all its computed values.
    missing = dict.fromkeys(values)
    for key in table:
        del missing[key]
    table.update(zip(missing, solve(missing)))
    return tuple(map(table.__getitem__, values))


def _finish(prepare, finish, raw):
    if len(raw) == 1:
        return (finish(prepare(next(iter(raw)))),)
    middle = tuple(map(prepare, raw))
    if len(middle) < 8:
        if middle.count(middle[0]) == len(middle):
            return (finish(middle[0]),) * len(middle)
        return tuple(map(finish, middle))
    keys = _probe(middle)
    if keys is None:
        return tuple(map(finish, middle))
    return _expand(middle, keys, lambda group: map(finish, group))


def run(prepare, finish, items):
    if len(items) < 16:
        return tuple(map(finish, map(prepare, items)))
    keys = _probe(items)
    if keys is None:
        return _finish(prepare, finish, items)
    return _expand(items, keys, lambda group: _finish(prepare, finish, group))
