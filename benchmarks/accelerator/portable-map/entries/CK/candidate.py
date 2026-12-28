"""Map new keys in order and consume known stretches directly from a dictionary."""


def _plain(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def run(function, items):
    n = len(items)
    if n < 8:
        return _plain(function, items)
    kind = type(items[0])
    if kind is not str and kind is not int and kind is not bytes:
        return _plain(function, items)
    for item in items:
        if type(item) is not kind:
            return _plain(function, items)

    try:
        if items[0] == items[-1] and items.count(items[0]) == n:
            return (function(items[0]),) * n
        return _blocks(function, items, n)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error


def _blocks(function, items, n):
    output = []
    cache = {}
    deferred = False
    while len(output) < n:
        start = len(output)
        block = items[start:start + 4096]
        if cache and not deferred:
            # extend preserves the successful prefix on the first missing key.
            try:
                output.extend(map(cache.__getitem__, block))
                continue
            except KeyError:
                if len(output) != start:
                    start = len(output)
                    block = items[start:start + 4096]

        keys = dict.fromkeys(block)
        if not cache or cache.keys().isdisjoint(keys):
            cache = keys
            deferred = len(keys) == len(block)
            if deferred:
                if len(block) == n:
                    return _plain(function, block)
                output.extend(map(function, block))
                if len(output) != len(block) + start:
                    raise RuntimeError("callback raised StopIteration")
                continue
            for key in keys:
                cache[key] = function(key)
        else:
            if deferred:
                # The preceding block was unique. Its keys and replies align.
                cache.update(zip(cache, output[-len(cache):]))
                deferred = False
            if len(cache) + len(keys) > 4096:
                cache = {key: cache[key] for key in keys if key in cache}
            for key in keys:
                if key not in cache:
                    cache[key] = function(key)
        if len(block) == n:
            return tuple(map(cache.__getitem__, block))
        output.extend(map(cache.__getitem__, block))
    return tuple(output)
