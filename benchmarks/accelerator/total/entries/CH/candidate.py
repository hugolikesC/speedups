"""Group at either stage, expanding to the original positions only once."""


def _groups(keys):
    n = len(keys)
    if n >= 64:
        # Contiguous ends plus a stride can expose periods longer than an end.
        step = 1 << (n.bit_length() // 2)
        sample = keys[:step] + keys[step:-step:step] + keys[-step:]
        count = len(set(sample))
        if count == len(sample):
            return None
        if count == 1 and keys.count(keys[0]) == n:
            return {keys[0]: None}

    table = dict.fromkeys(keys)
    # Decline the extra lookup pass when very little work would be saved.
    if 8 * len(table) > 7 * n:
        return None
    return table


def _expand(table, keys):
    if len(keys) < 512:
        return tuple(map(table.get, keys))
    from operator import itemgetter
    return itemgetter(*keys)(table)


def run(prepare, finish, items):
    n = len(items)
    if n < 12:
        if n > 1 and items[0] == items[-1] and items.count(items[0]) == n:
            return (finish(prepare(items[0])),) * n
        return tuple(map(finish, map(prepare, items)))

    sources = _groups(items)
    if sources is not None and len(sources) == 1:
        return (finish(prepare(items[0])),) * n

    # Keys in sources are in first occurrence order.
    values = tuple(map(prepare, items if sources is None else sources))
    groups = _groups(values)
    if groups is None:
        results = map(finish, values)
        if sources is None:
            return tuple(results)
    else:
        if len(groups) == 1:
            return (finish(values[0]),) * n
        for key in groups:
            groups[key] = finish(key)
        if sources is None:
            return _expand(groups, values)
        results = map(groups.get, values)

    # Only replace values of existing keys. No intermediate answer tuple.
    sources.update(zip(sources, results))
    return _expand(sources, items)
