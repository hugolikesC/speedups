"""Sample across the batch, then gather repeated values in bounded tiles."""


def _map(function, keys):
    result = tuple(map(function, keys))
    # StopIteration from a callback silently terminates a built-in map.
    if len(result) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return result


def _fill(function, block, old, gather):
    table = dict.fromkeys(block)
    if not old or table.keys().isdisjoint(old):
        values = _map(function, table)
        table.update(zip(table, values))
        if len(values) == len(block):
            return table, values
    else:
        try:
            for key in table:
                table[key] = old[key] if key in old else function(key)
        except StopIteration as error:
            raise RuntimeError("callback raised StopIteration") from error
    return table, gather(table)


def _tiles(function, items, itemgetter):
    table = None
    for start in range(0, len(items), 2048):
        block = items[start:start + 2048]
        if len(block) == 1:
            key = block[0]
            yield (table[key],) if key in table else _map(function, block)
            return
        gather = itemgetter(*block)
        if table:
            try:
                values = gather(table)
            except KeyError:
                pass
            else:
                yield values
                continue
        table, values = _fill(function, block, table, gather)
        yield values


def run(function, items):
    n = len(items)
    if n < 64:
        return _map(function, items)
    kind = type(items[0])
    if kind is not bytes and kind is not int and kind is not str:
        return _map(function, items)
    for item in items:
        if type(item) is not kind:
            return _map(function, items)

    # Contiguous ends catch adjacent repeats. A spread sample covers the middle.
    sample = items[:8] + items[8:-8:max(4, n // 80)] + items[-8:]
    distinct = len(set(sample))
    if distinct == len(sample):
        if kind is not bytes or n <= 256 or any(len(x) != 1 for x in sample):
            return _map(function, items)
    elif distinct == 1 and items.count(items[0]) == n:
        return _map(function, items[:1]) * n

    from operator import itemgetter

    if n <= 4096:
        return _fill(function, items, None, itemgetter(*items))[1]

    from itertools import chain

    return tuple(chain.from_iterable(_tiles(function, items, itemgetter)))
