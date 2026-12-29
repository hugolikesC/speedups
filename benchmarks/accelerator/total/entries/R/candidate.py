"""Choose between direct calls, a finish cache and bulk reconstruction."""


def _evidence(keys):
    n = len(keys)
    if n <= 64:
        sample = keys
    else:
        width = int(n ** 0.5)
        sample = keys[:width] + keys[width:-width:width] + keys[-width:]
    distinct = len(set(sample))
    if distinct == len(sample):
        return 0
    return 2 if 2 * distinct <= len(sample) else 1


def _expand(keys, table, answers):
    from operator import itemgetter

    # Only values change. Both traversals use the same key insertion order.
    table.update(zip(table, answers))
    return itemgetter(*keys)(table)


def _finish(fn, keys):
    n = len(keys)
    first = keys[0]
    if first == keys[-1] and keys.count(first) == n:
        return (fn(first),) * n
    evidence = _evidence(keys) if n > 8 else 0
    if evidence == 2:
        table = dict.fromkeys(keys)
        return _expand(keys, table, map(fn, table))
    if evidence:
        from functools import cache

        # The decorator copies metadata from our own function only.
        lookup = cache(lambda key: fn(key))
        return tuple(map(lookup, keys))
    return tuple(map(fn, keys))


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    first = items[0]
    if first == items[-1] and items.count(first) == n:
        return (finish(prepare(first)),) * n
    if n <= 8:
        return tuple(map(finish, map(prepare, items)))
    if _evidence(items) == 2:
        table = dict.fromkeys(items)
        answers = _finish(finish, tuple(map(prepare, table)))
        return _expand(items, table, answers)
    return _finish(finish, tuple(map(prepare, items)))
