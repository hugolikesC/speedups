"""Resolve pure two-stage requests in order, with job-local reuse."""


def _direct(prepare, finish, items):
    result = tuple(map(finish, map(prepare, items)))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _groups(items):
    # A small probe can justify grouping, never authorize a cache hit.
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return None
    sample = items[:4] + items[4:17:4] + items[-2:]
    for item in sample:
        if type(item) is not kind:
            return None
    count = len(set(sample))
    if count == len(sample):
        return None

    for item in items:
        if type(item) is not kind:
            return None
    if count == 1 and items.count(items[0]) == len(items):
        return {items[0]: None}
    keys = dict.fromkeys(items[:4096])
    for i in range(4096, len(items)):
        item = items[i]
        if len(keys) == 4096 and item not in keys:
            return None
        keys[item] = None
    return keys


def _resolve(prepare, finish, items):
    n = len(items)
    if n < 24:
        return _direct(prepare, finish, items)

    output = []
    append = output.append
    tables = {int: {}, str: {}, bytes: {}}
    active = None
    free = 4096
    width, gap = 16, 31
    start = 0
    while start < n:
        misses = 0
        stop = start + width
        for item in items[start:stop]:
            value = prepare(item)
            kind = type(value)
            if kind is not active:
                if kind is not int and kind is not str and kind is not bytes:
                    append(finish(value))
                    misses += 1
                    continue
                active = kind
                table = tables[kind]
                find = table.get
            pos = find(value)
            if pos is not None:
                append(output[pos])
                continue
            if not free:
                for pool in tables.values():
                    pool.clear()
                free = 4096
            table[value] = len(output)
            free -= 1
            misses += 1
            append(finish(value))

        start = stop
        if misses * 4 > 3 * width and start < n:
            stop = min(n, start + gap)
            output.extend(map(finish, map(prepare, items[start:stop])))
            if len(output) != stop:
                raise RuntimeError("callback raised StopIteration")
            start = stop
            width, gap = 16, min(255, gap * 2 + 1)
        else:
            width, gap = min(256, width * 2), 31
    return tuple(output)


def run(prepare, finish, items):
    if len(items) < 24:
        return _direct(prepare, finish, items)
    groups = _groups(items)
    try:
        if groups is None:
            return _resolve(prepare, finish, items)
        # Dictionary order gives exactly the first occurrence of each item.
        if len(groups) == 1:
            return (finish(prepare(items[0])),) * len(items)
        answers = _resolve(prepare, finish, tuple(groups))
        groups.update(zip(groups, answers))
        return tuple(map(groups.__getitem__, items))
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
