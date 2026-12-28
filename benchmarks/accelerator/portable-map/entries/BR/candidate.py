"""One-pass evaluation with bounded reuse and ordered block expansion."""


def _direct(function, values):
    result = tuple(map(function, values))
    # A callback's StopIteration can look like ordinary exhaustion of map.
    if len(result) != len(values):
        raise RuntimeError("callback raised StopIteration")
    return result


def _block(function, block, cache, itemgetter):
    size = len(block)
    first = block[0]
    if first == block[-1] and block.count(first) == size:
        if first not in cache:
            cache[first] = function(first)
        return (cache[first],) * size

    # A complete hit needs no distinct-key table for this block.
    if first in cache:
        try:
            return itemgetter(*block)(cache)
        except KeyError:
            pass

    if size >= 512:
        # Sample adjacent pairs at staggered offsets, without evaluating them.
        sample = block[::17] + block[1::17]
        if len(set(sample)) == len(sample):
            cache.clear()
            return _direct(function, block)

    keys = dict.fromkeys(block)
    if 4 * len(keys) > 3 * size:
        cache.clear()
        return _direct(function, block)
    for value in keys:
        if value not in cache:
            cache[value] = function(value)
    return itemgetter(*block)(cache)


def run(function, items):
    size = len(items)
    if size < 48:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)

    from itertools import repeat
    from operator import is_, itemgetter

    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)

    try:
        if size <= 1024:
            return _block(function, items, {}, itemgetter)
        if items[0] == items[-1] and items.count(items[0]) == size:
            return (function(items[0]),) * size

        cache = {}
        output = []
        for start in range(0, size, 1024):
            # Reserve space for a full block even if every key is new.
            if len(cache) > 3072:
                cache.clear()
            block = items[start:start + 1024]
            output.extend(_block(function, block, cache, itemgetter))
        return tuple(output)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
