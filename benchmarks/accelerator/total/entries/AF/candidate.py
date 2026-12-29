"""Use edge samples to choose direct evaluation, run expansion or a small table."""


def _scatter(values, observed, convert):
    # For a small vocabulary the edges may already contain every key.
    table = observed if values[len(values) // 2] in observed else dict.fromkeys(values)
    keys = tuple(table)
    table.update(zip(keys, convert(keys)))
    try:
        return tuple(map(table.__getitem__, values))
    except KeyError:
        missing = dict.fromkeys(values)
        for key in table:
            del missing[key]
        table.update(zip(missing, convert(tuple(missing))))
        return tuple(map(table.__getitem__, values))


def _project(prepare, finish, items):
    from itertools import chain, groupby

    n = len(items)
    if n < 8:
        return tuple(map(finish, map(prepare, items)))
    w = min(16, n // 2)
    left = tuple(map(prepare, items[:w]))
    right = tuple(map(prepare, items[-w:]))
    middle = items[w:-w]

    if left.count(left[0]) == w and right.count(right[0]) == w:
        # groupby compares each prepared key with the current run's key.
        first = finish(left[0])
        table = {left[0]: first}
        out = [first] * w
        for key, group in groupby(middle, prepare):
            length = len(tuple(group))
            if length == len(middle) and key == left[0] == right[0]:
                return (first,) * n
            if key not in table:
                table[key] = finish(key)
            out.extend([table[key]] * length)
        if right[0] not in table:
            table[right[0]] = finish(right[0])
        out.extend([table[right[0]]] * w)
        return tuple(out)

    stream = chain(left, map(prepare, middle), right)
    observed = dict.fromkeys(left + right)
    if len(observed) == 2 * w:
        return tuple(map(finish, stream))
    return _scatter(tuple(stream), observed, lambda keys: map(finish, keys))


def run(prepare, finish, items):
    n = len(items)
    if n and items[0] == items[-1] == items[n // 2] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n
    if n < 8:
        return tuple(map(finish, map(prepare, items)))
    w = min(16, n // 2)
    observed = dict.fromkeys(items[:w] + items[-w:])
    if len(observed) == 2 * w and (n == 2 * w or items[n // 2] not in observed):
        return _project(prepare, finish, items)
    return _scatter(items, observed, lambda keys: _project(prepare, finish, keys))
