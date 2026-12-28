"""Bounded first-batch map with ordered dictionary gathers."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _gather(function, items):
    from operator import itemgetter

    n = len(items)
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (function(items[0]),) * n
    width = 4096 if n <= 4096 else 2048
    output = []
    cache = {}
    for start in range(0, n, width):
        block = items[start:start + width]
        size = len(block)
        if cache and size > 1 and block[0] in cache:
            try:
                batch = itemgetter(*block)(cache)
            except KeyError:
                pass
            else:
                output.extend(batch)
                continue

        keys = dict.fromkeys(block)
        if cache:
            if keys.keys().isdisjoint(cache):
                cache = {}
        elif start:
            # The preceding block was unique. Index its answers only on overlap.
            earlier = items[start - width:start]
            if not keys.keys().isdisjoint(earlier):
                cache = dict(zip(earlier, output[-width:]))

        if not cache and len(keys) == size:
            batch = _direct(function, block)
        else:
            if cache:
                for key in keys:
                    keys[key] = cache[key] if key in cache else function(key)
            else:
                for key in keys:
                    keys[key] = function(key)
            cache = keys
            if len(keys) == 1:
                batch = (keys[block[0]],) * size
            else:
                batch = itemgetter(*block)(keys)
        if n <= width:
            return batch
        output.extend(batch)
    return tuple(output)


def run(function, items):
    try:
        if len(items) >= 16:
            kind = type(items[0])
            if kind is int or kind is str or kind is bytes:
                from itertools import repeat
                from operator import is_

                if all(map(is_, map(type, items), repeat(kind))):
                    return _gather(function, items)
        return _direct(function, items)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
