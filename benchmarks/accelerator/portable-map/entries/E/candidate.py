"""One-pass type gate with independent reuse decisions for bounded blocks."""


def _direct(function, items):
    result = tuple(map(function, items))
    # An ordinary map silently ends when a callback raises StopIteration.
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _lookup(function, items, cache):
    if cache and items[0] in cache and items[-1] in cache:
        try:
            return tuple(map(cache.__getitem__, items))
        except KeyError:
            pass
    current = dict.fromkeys(items)
    if not cache:
        if cache is None and len(current) == len(items):
            return _direct(function, items)
        for key in current:
            current[key] = function(key)
    else:
        for key in current:
            current[key] = cache[key] if key in cache else function(key)
    if cache is not None:
        if len(cache) + len(current) > 3072:
            cache.clear()
        cache.update(current)
    return tuple(map(current.__getitem__, items))


def _block(function, items, cache):
    n = len(items)
    if n >= 64:
        # Try a short period, then prove it on every element before tiling.
        try:
            p = items.index(items[0], 1, n // 2 + 1)
        except ValueError:
            p = 0
        if p and items[-1] == items[(n - 1) % p]:
            q, r = divmod(n, p)
            tile = items[:p]
            if items == tile * q + tile[:r]:
                result = _lookup(function, tile, cache)
                return result * q + result[:r]
        sample = items[::n // 32]
        if len(set(sample)) == len(sample) and (not cache or cache.keys().isdisjoint(sample)):
            return _direct(function, items)
    return _lookup(function, items, cache)


def run(function, items):
    n = len(items)
    if n < 16:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    try:
        if n <= 1024:
            return _block(function, items, None)
        cache = {}
        out = []
        for start in range(0, n, 1024):
            block = items[start:start + 1024]
            prev = start - 1024
            if start and block[0] == items[prev] and block == items[prev:prev + len(block)]:
                out.extend(out[prev:prev + len(block)])
            else:
                out.extend(_block(function, block, cache))
        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
