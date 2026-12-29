"""Collapse repeated inputs, then share finished values before expansion."""


def _periodic(keys, period):
    if period == 1:
        return keys[0] == keys[-1] and keys.count(keys[0]) == len(keys)
    return (2 * period <= len(keys)
            and keys[:period] == keys[period:2 * period]
            and keys[period:] == keys[:-period])


def _expand(tile, size):
    cycles, extra = divmod(size, len(tile))
    return tile * cycles + tile[:extra]


def run(prepare, finish, items):
    n = len(items)
    if n < 16:
        return tuple(map(finish, map(prepare, items)))
    # A sample suggests a route. Only a complete comparison permits tiling.
    half = min(128, max(8, n // 16))
    sample = items[:half] + items[-half:]
    distinct = len(set(sample))
    index = None
    if distinct == len(sample):
        keys = items
    elif _periodic(items, distinct):
        if distinct == 1:
            return (finish(prepare(items[0])),) * n
        keys = items[:distinct]
    else:
        index = dict.fromkeys(items)
        keys = index

    # Retain all work done on the prefix, even on the streaming route.
    from itertools import chain, islice

    stream = map(prepare, keys)
    prefix = tuple(islice(stream, len(sample)))
    groups = len(set(prefix))
    if groups == 1:
        # A long uniform prefix needs only a representative and its length.
        first = prefix[0]
        for known in range(len(prefix), len(keys), 512):
            block = tuple(islice(stream, 512))
            if block.count(first) != len(block):
                prefix = (first,) * known + block
                break
        else:
            return (finish(first),) * n
    if groups == len(prefix):
        answers = map(finish, chain(prefix, stream))
    else:
        prepared = prefix + tuple(stream)
        if groups > 1 and _periodic(prepared, groups):
            tile = tuple(map(finish, prepared[:groups]))
            answers = _expand(tile, len(keys))
        else:
            table = dict.fromkeys(prepared)
            for key in table:
                table[key] = finish(key)
            answers = map(table.__getitem__, prepared)

    if index is not None:
        index.update(zip(index, answers))
        return tuple(map(index.__getitem__, items))
    result = tuple(answers)
    return result if len(result) == n else _expand(result, n)
