"""Check eligibility once, then choose direct or ordered reconstruction per block."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _block(function, keys, cache, itemgetter):
    n = len(keys)
    first = keys[0]
    if first in cache:
        if n == 1:
            return (cache[first],)
        try:
            return itemgetter(*keys)(cache)
        except KeyError:
            pass
    if n < 16:
        return _direct(function, keys)
    if len(cache) + n > 3072:
        cache.clear()

    # A repeat of the first key proposes a period. Check every overlapping key.
    try:
        p = keys.index(first, 1)
    except ValueError:
        p = n
    if p * 2 <= n and keys[-1 - p] == keys[-1] and keys[p:] == keys[:-p]:
        unit = keys[:p]
    else:
        if p * 2 > n:
            sample = keys[::n // 32 + 1]
            if len(set(sample)) == len(sample) and not any(x in cache for x in sample):
                return _direct(function, keys)
        unit = keys

    try:
        for x in dict.fromkeys(unit):
            if x not in cache:
                cache[x] = function(x)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    if len(unit) == 1:
        return (cache[first],) * n
    values = itemgetter(*unit)(cache)
    if len(unit) == n:
        return values
    copies, tail = divmod(n, len(unit))
    return values * copies + values[:tail]


def run(function, items):
    if len(items) < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not bytes and kind is not str and kind is not int:
        return _direct(function, items)
    for x in items:
        if type(x) is not kind:
            return _direct(function, items)

    from operator import itemgetter
    if len(items) <= 1024:
        return _block(function, items, {}, itemgetter)
    result = []
    cache = {}
    previous = ()
    for i in range(0, len(items), 1024):
        block = items[i:i + 1024]
        if block != previous:
            values = _block(function, block, cache, itemgetter)
            previous = block
        result.extend(values)
    return tuple(result)
