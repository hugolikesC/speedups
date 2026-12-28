"""Map a batch with a bounded table built only in locally repetitive regions."""


def _apply(function, keys):
    results = tuple(map(function, keys))
    # map treats StopIteration from the function as the end of the input.
    if len(results) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return results


def _block(function, group, table, itemgetter):
    size = len(group)
    if size == 1:
        if group[0] in table:
            return (table[group[0]],)
        return _apply(function, group)

    if not table and size >= 128:
        sample = group[:16] + group[16::16]
        if len(set(sample)) == len(sample):
            return _apply(function, group)

    gather = itemgetter(*group)
    if table:
        try:
            return gather(table)
        except KeyError:
            pass

    # Dictionary insertion order is the order of first occurrences.
    keys = dict.fromkeys(group)
    missing = [x for x in keys if x not in table] if table else keys
    if len(missing) == size:
        table.clear()
        return _apply(function, group)

    table.update(zip(missing, _apply(function, missing)))
    result = gather(table)
    if len(table) > 3072:
        # Keep the current group and leave room for the next 1024 keys.
        table.clear()
        table.update(zip(group, result))
    return result


def run(function, items):
    size = len(items)
    if size < 128:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)

    from itertools import repeat
    from operator import is_, itemgetter

    if not all(map(is_, map(type, items), repeat(kind))):
        return _apply(function, items)
    if items[0] == items[-1] and items.count(items[0]) == size:
        return _apply(function, items[:1]) * size
    if size <= 1024:
        return _block(function, items, {}, itemgetter)

    table = {}
    out = []
    previous = ()
    for start in range(0, size, 1024):
        group = items[start:start + 1024]
        if group != previous:
            previous = group
            result = _block(function, group, table, itemgetter)
        out.extend(result)
    return tuple(out)
