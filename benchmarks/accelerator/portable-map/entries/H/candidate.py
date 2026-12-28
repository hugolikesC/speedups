"""A bounded first-batch map that can recover reuse after a cold scan."""


def _apply(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, items, start, out, cache):
    block = items[start:start + 2048]
    if start:
        for pos in (start - 2048, start - 4096):
            if pos >= 0 and items[pos] == block[0]:
                stop = pos + len(block)
                if items[pos:stop] == block:
                    return out[pos:stop]
    if cache and block[0] in cache:
        try:
            return tuple(map(cache.__getitem__, block))
        except KeyError:
            pass

    # A dense prefix and sparse grid meet even at odd repetition periods.
    step = 64 if len(block) >= 1024 else 16
    sample = block[:step] + block[step::step]
    keys = dict.fromkeys(sample)
    if not cache or keys.keys().isdisjoint(cache.keys()):
        # Recover previous direct results only on evidence of overlap.
        lo = max(0, start - 2 * len(block))
        if start and not keys.keys().isdisjoint(items[lo:start:step]):
            cache.clear()
            cache.update(zip(items[lo:start], out[lo:start]))
        elif len(keys) == len(sample):
            return _apply(function, block)

    if len(sample) != len(block):
        keys = dict.fromkeys(block)
    if keys.keys() <= cache.keys():
        return tuple(map(cache.__getitem__, block))
    if not cache or keys.keys().isdisjoint(cache.keys()):
        missing = keys
    else:
        missing = tuple(x for x in keys if x not in cache)
    if 4 * len(missing) > 3 * len(block):
        return _apply(function, block)

    if len(cache) + len(missing) > 4096:
        # Keep only the current hits before admitting a new working set.
        retained = {x: cache[x] for x in cache.keys() & keys.keys()}
        cache.clear()
        cache.update(retained)
    cache.update(zip(missing, _apply(function, missing)))
    if len(keys) == 1:
        return (cache[block[0]],) * len(block)
    return tuple(map(cache.__getitem__, block))


def run(function, items):
    n = len(items)
    if n < 24:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)
    for x in items:
        if type(x) is not kind:
            return _apply(function, items)

    if n <= 2048:
        return _block(function, items, 0, (), {})
    cache, out = {}, []
    for start in range(0, n, 2048):
        out.extend(_block(function, items, start, out, cache))
    return tuple(out)
