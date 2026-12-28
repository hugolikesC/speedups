"""Block-local admission with a deferred index for recurring distinct keys."""


def _direct(function, items):
    row = tuple(map(function, items))
    # map treats a callback's StopIteration as exhaustion.
    if len(row) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return row


def _replace(function, block, old):
    current = dict.fromkeys(block)
    try:
        for key in current:
            current[key] = old[key] if old and key in old else function(key)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return current


def run(function, items):
    n = len(items)
    if n < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)
    if items[0] == items[1] == items[-1] and items.count(items[0]) == n:
        return _direct(function, items[:1]) * n

    result = []
    cache = {}
    prior = ()
    for start in range(0, n, 2048):
        block = items[start:start + 2048]
        if cache and block[0] in cache:
            try:
                row = tuple(map(cache.__getitem__, block))
            except KeyError:
                pass
            else:
                result.extend(row)
                prior = ()
                continue

        probe = block
        if len(block) > 256:
            probe = block[:64] + block[64:-64:16] + block[-64:]
        distinct = set(probe)
        reuse = len(distinct) * 8 <= len(probe) * 7
        if not reuse and cache:
            checks = probe[::max(1, len(probe) // 16)]
            reuse = 3 * sum(x in cache for x in checks) >= len(checks)
        if not reuse and prior and len(block) >= 512:
            if len(distinct.intersection(prior)) * 16 >= len(probe):
                # The preceding direct block already paid for these answers.
                cache = dict(zip(items[start - 2048:start], result[-2048:]))
                reuse = True

        if reuse:
            cache = _replace(function, block, cache)
            row = tuple(map(cache.__getitem__, block))
            prior = ()
        else:
            row = _direct(function, block)
            prior = probe
        if n <= 2048:
            return row
        result.extend(row)
    return tuple(result)
