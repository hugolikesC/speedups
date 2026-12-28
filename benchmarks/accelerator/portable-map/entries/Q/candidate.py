"""Select direct or shared work locally as a batch changes."""


def _direct(function, items):
    values = tuple(map(function, items))
    # map treats StopIteration from the function as exhaustion.
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _indexed(function, part, cache):
    if cache and part[0] in cache:
        try:
            return tuple(map(cache.__getitem__, part))
        except KeyError:
            pass
    distinct = dict.fromkeys(part)
    if len(cache) + len(distinct) > 3072:
        cache.clear()
    pending = [x for x in distinct if x not in cache] if cache else distinct
    cache.update(zip(pending, _direct(function, pending)))
    return tuple(map(cache.__getitem__, part))


def _weight(keys, text):
    return 8 * len(keys) + sum(map(len, keys)) if text else len(keys)


def _block(function, part, cache, text):
    # Prove a cycle against every position before repeating its results.
    if part[0] in part[1:65]:
        period = part.index(part[0], 1)
        if part[-1] == part[-1 - period] and part[period:] == part[:-period]:
            base = _indexed(function, part[:period], cache)
            copies, tail = divmod(len(part), period)
            return base * copies + base[:tail]

    # Probe backwards from the end, including a newly repetitive tail.
    step = (len(part) + 31) // 32
    sample = part[::-step]
    missing = set(sample)
    if cache:
        missing = missing.difference(cache)
    if len(missing) == len(sample):
        return _direct(function, part)
    if 8 * _weight(missing, text) > 7 * _weight(sample, text):
        return _direct(function, part)
    return _indexed(function, part, cache)


def run(function, items):
    if len(items) < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not str and kind is not int and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    text = kind is not int
    cache = {}
    if len(items) <= 512:
        return _block(function, items, cache, text)
    previous = ()
    result = []
    for start in range(0, len(items), 512):
        part = items[start:start + 512]
        if part != previous:
            values = _block(function, part, cache, text)
            previous = part
        result.extend(values)
    return tuple(result)
