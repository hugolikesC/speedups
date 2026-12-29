"""Group recurring inputs and sample the actual arguments to finish."""


def _uniform(values):
    first = values[0]
    n = len(values)
    return first == values[-1] == values[n // 2] and values.count(first) == n


def _recurs(values, threshold):
    # Disjoint positions at both ends and at intervals through the middle.
    n = len(values)
    step = int(n ** 0.5)
    sample = values[:step] + values[step:n - step:step] + values[-step:]
    return len(sample) - len(set(sample)) >= threshold


def _expand(table, answers, values):
    # Replacing values for existing keys preserves their insertion order.
    table.update(zip(table, answers))
    return tuple(map(table.__getitem__, values))


def _render(finish, prepared):
    if _uniform(prepared):
        return (finish(prepared[0]),) * len(prepared)
    if len(prepared) < 8 or not _recurs(prepared, 2):
        return tuple(map(finish, prepared))
    if len(prepared) < 256:
        keys = dict.fromkeys(prepared)
        return _expand(keys, tuple(map(finish, keys)), prepared)

    from functools import cache

    # The decorator sees only our own function, never the supplied callable.
    lookup = cache(lambda value: finish(value))
    return tuple(map(lookup, prepared))


def run(prepare, finish, items):
    if len(items) < 8:
        return tuple(map(finish, map(prepare, items)))
    if _uniform(items):
        return (finish(prepare(items[0])),) * len(items)
    if _recurs(items, 3):
        keys = dict.fromkeys(items)
        answers = _render(finish, tuple(map(prepare, keys)))
        return _expand(keys, answers, items)
    return _render(finish, tuple(map(prepare, items)))
